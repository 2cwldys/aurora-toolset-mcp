"""Build one tileset in Blender. nwn_mdl.py writes the game's models.

tileforge runs this headless:
    blender.exe -b --factory-startup --python build_tileset.py -- <job.json> <out_dir> <render|fast|norender>

job.json carries the tileset design, so this file holds no theme of its own.
Every tile comes from one 3x3 cell grid, so neighbouring tiles line up in any rotation.
"""
import json
import math
import os
import struct
import sys
from collections import defaultdict

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edges
import nwn_mdl

CUTS = (-5.0, -2.5, 2.5, 5.0)   # wall/floor lines; matches the stock dungeon layout
WALK_TOP = 3.0                  # stock walkmesh top, lower than the visible wall
SPLIT_Z = 2.0                   # geometry above this fades when the camera is behind it
PILASTER_W, PILASTER_D = 0.35, 0.22
PILLAR_OVERSHOOT = 0.15
DOOR_HALF = 1.0                 # stock generic doors are 2m wide
DOOR_TOP = 3.0                  # and just under 3m tall
LINTEL_D = 0.4                  # depth of wall each tile adds above the door
FRAME_PROUD = 0.03
GLOW_H, GLOW_D = 0.1, 0.04
TEX_REPEAT = 5.0                # metres per texture repeat
STAIR_X0 = -3.5                 # stairs climb from here to the cliff at CUTS[2]
STAIR_HALF = 1.5
STEP_RISE = 0.25
LIFT_X1 = 4.0                   # the lift booth stands between the cliff and here
SHAFT_WALL = 0.15
EDGE_Z = 0.01                   # stock lays a road so far over the grass
DOOR_RECESS = 1.4               # depth of the doorway cut into a feature
FRAME_W, FRAME_D, FRAME_TOP = 0.3, 0.12, 3.25

MODEL_TEXTURE = 1024            # the largest texture taken from an imported model

JOB = {}
FEATURE_MESHES = {}
MODELS = {}                     # file -> {material key: [(points with uv, smooth), ...]}
GLOWING = {"glow"}              # materials that light themselves
DECK_Z = 0.02                   # a bridge lies over its bank
DECK = 0.35                     # metres: how thick it is
PARAPET_W, PARAPET_H = 0.25, 0.55
LIQUID = {}                     # letter of a ground that is a liquid -> (its number, its design)
SHORE = 0.1, 2.0                # a bed goes down between so many metres from its shore. The corner cells are 2.5 m wide, so tiles agree at their edges
WAVES = 0.35                    # metres: how far the line of the water strays. It has to stay above the strip of the bank's soft edge, or one sees where that ends
ROUND = 2.5                     # the radius of a corner of the water. No more than a corner cell, or tiles wouldn't agree at their edges
FINE = 0.625                    # metres between the points of a bed: half a strip of a soft edge
SOFT = set()                    # grounds whose edge is no straight line
FLUID = set()                   # materials of liquids
COVERS = {}                     # pictures that cover more than TEX_REPEAT, in metres
QUICK = False                   # quick previews: seconds in place of minutes


# --------------------------------------------------------------------------- textures

def fractal_noise(n, beta, seed):
    """Seamless noise in 0..1, made by shaping white noise in frequency space."""
    rng = np.random.default_rng(seed)
    spectrum = np.fft.rfft2(rng.standard_normal((n, n)))
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.rfftfreq(n)[None, :]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    spectrum /= f ** beta
    spectrum[0, 0] = 0
    out = np.fft.irfft2(spectrum, s=(n, n))
    out -= out.min()
    return out / out.max()


def block_layout(n, rows, cols, stagger, wobble, seed):
    """Return per-pixel block id and distance to the nearest block edge, in pixels."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    x = x + (fractal_noise(n, 1.6, seed) - 0.5) * wobble
    y = y + (fractal_noise(n, 1.6, seed + 1) - 0.5) * wobble
    bh, bw = n / rows, n / cols
    row = np.floor(y / bh).astype(int) % rows
    x = x + np.where(row % 2 == 1, bw / 2, 0) * stagger
    col = np.floor(x / bw).astype(int) % cols
    dy = np.mod(y, bh)
    dx = np.mod(x, bw)
    edge = np.minimum(np.minimum(dx, bw - dx), np.minimum(dy, bh - dy))
    return row * cols + col, edge


def shade(height, strength):
    """Fake directional light from a height map so joints read as carved."""
    gx = np.roll(height, -1, 1) - np.roll(height, 1, 1)
    gy = np.roll(height, -1, 0) - np.roll(height, 1, 0)
    return np.clip(1.0 + strength * (gx + gy), 0.6, 1.18)


def blocks_texture(t):
    n, seed, joint = t["size"], t["seed"], t["joint"]
    rows, cols = t["rows"], t["cols"]
    ids, edge = block_layout(n, rows, cols, int(t["stagger"]), n / 40, seed)
    rng = np.random.default_rng(seed + 2)
    per_block = rng.uniform(0.84, 1.04, rows * cols)[ids]
    grain = fractal_noise(n, 1.1, seed + 3)
    blotch = fractal_noise(n, 1.9, seed + 4)
    pits = np.clip((fractal_noise(n, 0.7, seed + 5) - 0.62) * 6, 0, 1)
    bevel = np.clip((edge - joint) / (joint * 2.2), 0, 1)
    height = bevel ** 0.6 + grain * 0.22 - pits * 0.2
    value = per_block * (0.68 + grain * 0.3 + blotch * 0.26) * (1 - pits * 0.32)
    value = value * shade(height, 2.2)
    rgb = value[..., None] * np.array(t["tint"])
    joint_mask = np.clip((edge - joint * 0.5) / (joint * 0.7), 0, 1)[..., None]
    rgb = rgb * joint_mask + np.array(t["mortar"]) * (0.7 + grain[..., None] * 0.5) * (1 - joint_mask)
    return np.clip(rgb, 0, 1)


def planks_texture(t):
    """Boards run vertically; grain is noise smeared along each board."""
    n, seed, joint = t["size"], t["seed"], t["joint"]
    rows, cols = t["rows"], t["cols"]
    ids, edge = block_layout(n, rows, cols, int(t["stagger"]), n / 300, seed)
    rng = np.random.default_rng(seed + 2)
    per_board = rng.uniform(0.78, 1.08, rows * cols)[ids]
    streak = fractal_noise(n, 1.0, seed + 3)
    for shift in (1, 2, 4, 8, 16, 32, 64):
        streak = (streak + np.roll(streak, shift, 0)) / 2
    streak = (streak - streak.min()) / (streak.max() - streak.min())
    knots = np.clip((fractal_noise(n, 1.4, seed + 4) - 0.8) * 7, 0, 1)
    value = per_board * (0.62 + streak * 0.55) * (1 - knots * 0.4)
    rgb = value[..., None] * np.array(t["tint"])
    joint_mask = np.clip((edge - joint * 0.4) / (joint * 0.6), 0, 1)[..., None]
    return np.clip(rgb * joint_mask + np.array(t["mortar"]) * (1 - joint_mask), 0, 1)


def panels_texture(t):
    """Straight-edged plates with a rivet in each corner."""
    n, seed, joint = t["size"], t["seed"], t["joint"]
    rows, cols = t["rows"], t["cols"]
    ids, edge = block_layout(n, rows, cols, int(t["stagger"]), 0, seed)
    rng = np.random.default_rng(seed + 2)
    per_panel = rng.uniform(0.88, 1.04, rows * cols)[ids]
    wear = fractal_noise(n, 1.5, seed + 3)
    scratches = np.clip((fractal_noise(n, 0.5, seed + 4) - 0.66) * 5, 0, 1)
    value = per_panel * (0.78 + wear * 0.26) + scratches * 0.12
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    bh, bw = n / rows, n / cols
    inset = max(joint * 3.0, n / 64)
    rx = np.minimum(np.abs(np.mod(x, bw) - inset), np.abs(np.mod(x, bw) - (bw - inset)))
    ry = np.minimum(np.abs(np.mod(y, bh) - inset), np.abs(np.mod(y, bh) - (bh - inset)))
    rivet = np.clip(1.5 - np.hypot(rx, ry) / max(joint * 0.8, 1.5), 0, 1)
    height = np.clip((edge - joint) / (joint * 1.5), 0, 1) + rivet * 0.7
    value = value * shade(height, 1.6)
    rgb = value[..., None] * np.array(t["tint"])
    joint_mask = np.clip((edge - joint * 0.5) / (joint * 0.5), 0, 1)[..., None]
    return np.clip(rgb * joint_mask + np.array(t["mortar"]) * (1 - joint_mask), 0, 1)


def rough_texture(t):
    """Jointless ground: the mortar colour becomes the darker speckle."""
    n, seed = t["size"], t["seed"]
    broad = fractal_noise(n, 1.2, seed)   # gentle, or the 5m repeat shows as a pattern
    fine = fractal_noise(n, 0.9, seed + 1)
    speckle = np.clip((fractal_noise(n, 0.6, seed + 2) - 0.55) * 4, 0, 1)[..., None]
    value = (0.82 + broad * 0.12 + fine * 0.2) * shade(broad * 0.3 + fine * 0.5, 2.5)
    rgb = value[..., None] * np.array(t["tint"])
    return np.clip(rgb * (1 - speckle) + np.array(t["mortar"]) * speckle, 0, 1)


def solid_texture(t):
    grain = fractal_noise(t["size"], 1.3, t["seed"])
    return np.clip((0.93 + grain * 0.14)[..., None] * np.array(t["tint"]), 0, 1)


PATTERNS = {"blocks": blocks_texture, "planks": planks_texture, "panels": panels_texture,
            "rough": rough_texture, "solid": solid_texture}


def write_tga(path, rgb):
    """Uncompressed 24-bit TGA, bottom-left origin like the stock game files. 32-bit if there is a fourth channel, alpha."""
    channels = [2, 1, 0, 3][:rgb.shape[2]]
    data = (np.clip(rgb[::-1][:, :, channels], 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = data.shape[:2]
    with open(path, "wb") as f:
        f.write(struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 8 * len(channels), 8 if len(channels) == 4 else 0))
        f.write(data.tobytes())


def read_tga(path):
    """What write_tga wrote, 0 to 1, with the top row first."""
    with open(path, "rb") as f:
        data = f.read()
    width, height, depth = struct.unpack("<HHB", data[12:17])
    return np.frombuffer(data, np.uint8, offset=18).reshape(height, width, depth // 8)[::-1, :, [2, 1, 0, 3][:depth // 8]] / 255


def import_artwork(source, target):
    """Rewrite the artist's image in the stock TGA layout, at power-of-two dimensions."""
    image = bpy.data.images.load(source)
    width, height = (2 ** int(math.log2(side)) for side in image.size)
    if (width, height) != tuple(image.size):
        print(f"resizing {source} from {tuple(image.size)} to {(width, height)}")
        image.scale(width, height)
    pixels = np.array(image.pixels[:]).reshape(height, width, image.channels)[..., :3]
    write_tga(target, pixels[::-1])   # Blender stores the bottom row first
    bpy.data.images.remove(image)


# how the game moves the picture of its own water
MOVES = """proceduretype arturo
channelscale 4
0
0
0
0
channeltranslate 4
0
0
1
0.5
distort 1
arturowidth 32
arturoheight 32
distortionamplitude 6
speed 20
defaultheight 64
defaultwidth 64
"""


def all_textures():
    yield from JOB["textures"].items()
    for prefix, items in (("x", JOB.get("crossers") or []), ("t", JOB.get("terrains") or [])):
        for number, item in enumerate(items):
            yield f"{prefix}{number}", item["texture"]


def make_textures(folder):
    os.makedirs(folder, exist_ok=True)
    for stale in os.listdir(folder):
        os.remove(os.path.join(folder, stale))
    paths = {}
    for key, spec in all_textures():
        if spec.get("meters", TEX_REPEAT) != TEX_REPEAT:
            COVERS[key] = spec["meters"]
    for key, spec in JOB["textures"].items():
        paths[key] = os.path.join(folder, f"{JOB['prefix']}_{key}.tga")
        if spec.get("file"):
            import_artwork(spec["file"], paths[key])
        else:
            write_tga(paths[key], PATTERNS[spec["pattern"]](spec))
    for prefix, items in (("x", JOB.get("crossers") or []), ("t", JOB.get("terrains") or [])):
        for number, item in enumerate(items):
            key = f"{prefix}{number}"
            paths[key] = os.path.join(folder, f"{JOB['prefix']}_{key}.tga")
            if item["texture"].get("file"):
                import_artwork(item["texture"]["file"], paths[key])
            else:
                write_tga(paths[key], PATTERNS[item["texture"]["pattern"]](item["texture"]))
            if item.get("edge") == "soft":
                SOFT.add(f"kit{key}_lo")
                side = item["width"] / 2 if prefix == "x" else CUTS[2]
                under = read_tga(paths["floor"])[..., :3].mean(axis=(0, 1))
                border = edges.Edge(read_tga(paths[key])[::-1], side, 7 + 10 * number + (prefix == "t"), under, COVERS.get(key, TEX_REPEAT))
                for letter, picture in (("e", border.strips()), ("c", border.corners())):
                    paths[key + letter] = paths[key].replace(".tga", f"{letter}.tga")
                    write_tga(paths[key + letter], picture[::-1])
    for number, item in enumerate(JOB.get("terrains") or []):
        if liquid := item.get("liquid"):
            key = f"l{number}"
            paths[key] = os.path.join(folder if not liquid.get("game") else os.path.dirname(folder), f"{JOB['prefix']}_{key}.tga")
            import_artwork(liquid["file"], paths[key])
            if liquid.get("deck"):
                paths[f"d{number}"] = os.path.join(folder, f"{JOB['prefix']}_d{number}.tga")
                import_artwork(liquid["deck"]["file"], paths[f"d{number}"])
            if liquid["kind"] == "lava":
                GLOWING.add(key)
            elif not liquid.get("game"):
                with open(paths[key].replace(".tga", ".txi"), "w", newline="\r\n") as f:
                    f.write(MOVES)
    glow = JOB["geometry"]["glowStrip"]
    if glow:
        paths["glow"] = os.path.join(folder, f"{JOB['prefix']}_glow.tga")
        write_tga(paths["glow"], np.ones((64, 64, 3)) * np.array(glow["color"]))
    for feature in JOB.get("features") or []:
        for part in feature["parts"]:
            if part["shape"] == "model" and part["file"] not in MODELS:
                import_model(part["file"], folder, paths)
    return paths


# --------------------------------------------------------------------------- imported models

def material_look(mat):
    """-> (image or None, colour, glows, see-through) of a Blender material."""
    if mat is None or not mat.node_tree:
        return None, tuple(mat.diffuse_color[:3]) if mat else (0.8, 0.8, 0.8), False, False
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return None, tuple(mat.diffuse_color[:3]), False, False

    def source(name):
        """The image that feeds an input, through any nodes in between."""
        todo, seen = [link.from_node for link in bsdf.inputs[name].links], set()
        while todo:
            node = todo.pop()
            if node.type == "TEX_IMAGE" and node.image:
                return node.image
            if node not in seen:
                seen.add(node)
                todo.extend(link.from_node for put in node.inputs for link in put.links)
        return None

    shines = bsdf.inputs["Emission Strength"].default_value > 0
    glow_image, glow_color = source("Emission Color"), tuple(bsdf.inputs["Emission Color"].default_value[:3])
    glows = shines and (glow_image is not None or max(glow_color) > 0.01)
    alpha = bool(bsdf.inputs["Alpha"].links) or bsdf.inputs["Alpha"].default_value < 0.999
    image, color = source("Base Color"), tuple(bsdf.inputs["Base Color"].default_value[:3])
    if glows and image is None:
        image, color = glow_image, glow_color
    return image, color, glows, alpha


def model_texture(mat, target):
    image, color, glows, alpha = material_look(mat)
    if image is None:       # colours are linear in Blender, and as seen in a texture
        seen = [12.92 * c if c <= 0.0031308 else 1.055 * min(c, 1.0) ** (1 / 2.4) - 0.055 for c in color]
        write_tga(target, np.ones((16, 16, 3)) * np.array(seen))
        return glows
    copy = image.copy()
    size = tuple(min(MODEL_TEXTURE, 2 ** round(math.log2(max(side, 1)))) for side in copy.size)
    if size != tuple(copy.size):
        print(f"resizing {image.name} from {tuple(copy.size)} to {size}")
        copy.scale(*size)
    pixels = np.array(copy.pixels[:]).reshape(size[1], size[0], copy.channels)
    channels = 4 if alpha and copy.channels == 4 and pixels[..., 3].min() < 0.99 else 3
    if copy.channels < 3:
        pixels, channels = np.repeat(pixels[..., :1], 3, axis=2), 3
    write_tga(target, pixels[::-1, :, :channels])
    bpy.data.images.remove(copy)
    return glows


def import_model(file, folder, paths):
    """Read a .glb: its faces per material, in the model's own metres, and a texture for each material."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=file)
    added = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    keys, faces = {}, {}
    for obj in sorted((o for o in added if o.type == "MESH"), key=lambda o: o.name):
        shown = obj.evaluated_get(depsgraph)
        data = shown.to_mesh()
        data.calc_loop_triangles()
        uv = data.uv_layers.active.data if data.uv_layers.active else None
        mirrored = obj.matrix_world.determinant() < 0
        points = [obj.matrix_world @ v.co for v in data.vertices]
        for tri in data.loop_triangles:
            mat = obj.material_slots[tri.material_index].material if tri.material_index < len(obj.material_slots) else None
            name = mat.name if mat else ""
            if name not in keys:
                number = sum(key.startswith("m") for key in paths)
                keys[name] = f"m{number}"
                paths[keys[name]] = os.path.join(folder, f"{JOB['prefix']}_m{number}.tga")
                if model_texture(mat, paths[keys[name]]):
                    GLOWING.add(keys[name])
            corners = [(*points[v], *(uv[loop].uv if uv else (0.0, 0.0))) for v, loop in zip(tri.vertices, tri.loops)]
            faces.setdefault(keys[name], []).append((corners[::-1] if mirrored else corners, tri.use_smooth))
        shown.to_mesh_clear()
    for obj in added:
        bpy.data.objects.remove(obj)
    if not faces:
        raise ValueError(f"{file} has no meshes")
    MODELS[file] = faces
    print(f"model {os.path.basename(file)}: {sum(map(len, faces.values()))} triangles, {len(faces)} materials")


def make_material(key, path):
    mat = bpy.data.materials.new(f"{JOB['prefix']}_{key}")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.85
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if tex.image.depth == 32:
        mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    if key in GLOWING:
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 6.0 if key == "glow" else 1.0
    return mat


# --------------------------------------------------------------------------- tile logic

def cell_is_wall(corners, col, row):
    """3x3 grid, col/row 0 at bottom left. A shared edge cell depends only on the two
    corners of that edge, which is what makes every neighbouring pair of tiles match."""
    tl, tr, br, bl = (c == "W" for c in corners)
    return {
        (0, 2): tl, (2, 2): tr, (2, 0): br, (0, 0): bl,
        (1, 2): tl and tr, (2, 1): tr and br, (1, 0): bl and br, (0, 1): tl and bl,
        (1, 1): tl and tr and br and bl,
    }[(col, row)]


def cell_ground(corners, col, row):
    """Which terrain a cell shows. Like Wall, it depends only on the corners a cell touches, so
    neighbours agree. Where terrains meet, the later one in the list wins. A liquid is like Wall:
    it needs all corners, so both block the same cells and there's always a way around."""
    tl, tr, br, bl = corners
    touching = {
        (0, 2): tl, (2, 2): tr, (2, 0): br, (0, 0): bl,
        (1, 2): tl + tr, (2, 1): tr + br, (1, 0): bl + br, (0, 1): tl + bl,
        (1, 1): tl + tr + br + bl,
    }[(col, row)]
    around = touching.replace("W", "")
    return max([c for c in around if c not in LIQUID] or around or "F")


def cell_rects(tile):
    """Split the tile into rectangles: (x0, y0, x1, y1, is_wall, is_passage).

    Without doors this is the plain 3x3 grid. A door cuts a 2m passage through the wall
    cell on its edge, and through the centre too when that cell is solid."""
    corners, doors = tile["corners"], tile["doors"]
    h = DOOR_HALF
    edge_cells = {(1, 2): "T", (2, 1): "R", (1, 0): "B", (0, 1): "L"}
    rects = []
    for col in range(3):
        for row in range(3):
            wall = cell_is_wall(corners, col, row)
            x0, x1, y0, y1 = CUTS[col], CUTS[col + 1], CUTS[row], CUTS[row + 1]
            door = edge_cells.get((col, row), "")
            if door and door in doors:
                if door in "TB":
                    rects += [(x0, y0, -h, y1, True, False), (-h, y0, h, y1, False, True),
                              (h, y0, x1, y1, True, False)]
                else:
                    rects += [(x0, y0, x1, -h, True, False), (x0, -h, x1, h, False, True),
                              (x0, h, x1, y1, True, False)]
            elif (col, row) == (1, 1) and wall and doors:
                open_cells = {(0, 0): True, (0, 1): "T" in doors, (0, -1): "B" in doors,
                              (1, 0): "R" in doors, (-1, 0): "L" in doors}
                xs, ys = (x0, -h, h, x1), (y0, -h, h, y1)
                for i in range(3):
                    for j in range(3):
                        carved = open_cells.get((i - 1, j - 1), False)
                        rects.append((xs[i], ys[j], xs[i + 1], ys[j + 1], not carved, carved))
            else:
                rects.append((x0, y0, x1, y1, wall, False))
    return rects


def wall_runs(tile):
    """Wall/floor boundaries inside a tile as (start, end, normal towards the floor, in_passage)."""
    rects = cell_rects(tile)
    floors = [r for r in rects if not r[4]]
    runs = []

    for x0, y0, x1, y1, wall, _ in rects:
        if not wall:
            continue
        for fx0, fy0, fx1, fy1, _, passage in floors:
            lo, hi = max(y0, fy0), min(y1, fy1)
            if fx0 == x1 and lo < hi:
                runs.append(((x1, lo), (x1, hi), (1, 0), passage))
        for fx0, fy0, fx1, fy1, _, passage in floors:
            lo, hi = max(y0, fy0), min(y1, fy1)
            if fx1 == x0 and lo < hi:
                runs.append(((x0, hi), (x0, lo), (-1, 0), passage))
        for fx0, fy0, fx1, fy1, _, passage in floors:
            lo, hi = max(x0, fx0), min(x1, fx1)
            if fy0 == y1 and lo < hi:
                runs.append(((hi, y1), (lo, y1), (0, 1), passage))
        for fx0, fy0, fx1, fy1, _, passage in floors:
            lo, hi = max(x0, fx0), min(x1, fx1)
            if fy1 == y0 and lo < hi:
                runs.append(((lo, y0), (hi, y0), (0, -1), passage))
    return runs


def turn_points(runs):
    """Points where the wall line changes direction; these get a corner pillar."""
    seen = {}
    for a, b, n, passage in runs:
        if passage:
            continue
        for p in (a, b):
            seen.setdefault(p, set()).add(n)
    return [p for p, normals in seen.items()
            if len({abs(n[0]) for n in normals}) > 1]


class MeshBuilder:
    """Collects quads with their own vertices, so every face stays flat shaded."""

    def __init__(self):
        self.verts, self.faces, self.uvs, self.smooth = [], [], [], []

    def quad(self, pts, uvs, smooth=False):
        base = len(self.verts)
        self.smooth.append(smooth)
        self.verts.extend(pts)
        self.faces.append(tuple(range(base, base + len(pts))))
        self.uvs.extend(uvs)

    def flat(self, x0, y0, x1, y1, z):
        pts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        self.quad(pts, [(p[0] / TEX_REPEAT, p[1] / TEX_REPEAT) for p in pts])

    def upright(self, a, b, z0, z1, offset=(0.0, 0.0)):
        """Vertical quad from a to b. Its front faces right of the a->b direction."""
        ax, ay = a[0] + offset[0], a[1] + offset[1]
        bx, by = b[0] + offset[0], b[1] + offset[1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        u0 = (a[0] * ux + a[1] * uy) / TEX_REPEAT
        u1 = u0 + length / TEX_REPEAT
        v0, v1 = z0 / TEX_REPEAT, z1 / TEX_REPEAT
        self.quad([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)],
                  [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def ledge(self, a, b, normal, depth, z):
        """Flat strip running along a wall, sticking out towards the floor."""
        ox, oy = normal[0] * depth, normal[1] * depth
        pts = [(a[0] + ox, a[1] + oy, z), (b[0] + ox, b[1] + oy, z), (b[0], b[1], z), (a[0], a[1], z)]
        self.quad(pts, [(p[0] / TEX_REPEAT, p[1] / TEX_REPEAT) for p in pts])


def facing_floor(a, b, n):
    """upright() faces right of a->b, so order the ends to face the floor."""
    return (a, b) if (b[0] - a[0]) * n[1] - (b[1] - a[1]) * n[0] < 0 else (b, a)


def build_geometry(tile):
    """Return {part: MeshBuilder}. Parts ending in _hi fade with the camera."""
    g = JOB["geometry"]
    wall_h = g["wallHeight"]
    parts = {k: MeshBuilder() for k in ("floor", "wall_lo", "wall_hi", "trim_lo", "trim_hi", "cap", "glow")}
    for x0, y0, x1, y1, wall, _ in cell_rects(tile):
        parts["cap" if wall else "floor"].flat(x0, y0, x1, y1, wall_h if wall else 0.0)

    split = max(SPLIT_Z, g["plinthHeight"] + 0.1)
    split = min(split, wall_h - g["corniceHeight"] - 0.1)
    runs = wall_runs(tile)
    for a, b, n, passage in runs:
        a, b = facing_floor(a, b, n)
        if passage:
            # bare walls, so nothing sticks out into the path of the door
            parts["wall_lo"].upright(a, b, 0.0, split)
            parts["wall_hi"].upright(a, b, split, wall_h)
            continue
        plinth = (n[0] * g["plinthDepth"], n[1] * g["plinthDepth"])
        cornice = (n[0] * g["corniceDepth"], n[1] * g["corniceDepth"])
        parts["trim_lo"].upright(a, b, 0.0, g["plinthHeight"], plinth)
        parts["trim_lo"].ledge(a, b, n, g["plinthDepth"], g["plinthHeight"])
        parts["wall_lo"].upright(a, b, g["plinthHeight"], split)
        parts["wall_hi"].upright(a, b, split, wall_h - g["corniceHeight"])
        parts["trim_hi"].upright(a, b, wall_h - g["corniceHeight"], wall_h, cornice)
        parts["trim_hi"].ledge(a, b, n, g["corniceDepth"], wall_h)
        if g["glowStrip"]:
            z = g["glowStrip"]["height"]
            parts["glow"].upright(a, b, z - GLOW_H / 2, z + GLOW_H / 2, (n[0] * GLOW_D, n[1] * GLOW_D))

    def column(x0, y0, x1, y1, top):
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            parts["trim_lo"].upright(a, b, 0.0, split)
            parts["trim_hi"].upright(a, b, split, top)
        parts["trim_hi"].flat(x0, y0, x1, y1, top)

    r = g["pillarRadius"]
    for x, y in turn_points(runs):
        column(x - r, y - r, x + r, y + r, wall_h + PILLAR_OVERSHOOT)

    # long runs get a pilaster so walls don't read as one flat sheet
    if g["pilasters"]:
        w, d = PILASTER_W, PILASTER_D
        for a, b, n, passage in runs:
            if not passage and math.dist(a, b) > 3.0:
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                tx, ty = abs(n[1]) * w, abs(n[0]) * w
                xs = (mx - tx, mx + tx, mx + n[0] * d)
                ys = (my - ty, my + ty, my + n[1] * d)
                column(min(xs), min(ys), max(xs), max(ys), wall_h)

    add_doorways(tile, parts, column)
    return parts


def add_doorways(tile, parts, column):
    """Frame each passage where it meets a room and close the wall above the door."""
    g = JOB["geometry"]
    wall_h, r, h = g["wallHeight"], g["pillarRadius"], DOOR_HALF
    room_centre = not cell_is_wall(tile["corners"], 1, 1)
    for door in tile["doors"]:
        hook = JOB["doorHooks"][door]
        ox, oy = hook["x"] / 5.0, hook["y"] / 5.0     # unit vector out through the door
        sx, sy = abs(oy), abs(ox)                     # unit vector along the wall

        if room_centre:
            for side in (-1, 1):
                # stand slightly proud of the passage wall, or the two faces z-fight
                near, far = side * (h - FRAME_PROUD), side * (h + 2 * r)
                cx, cy = ox * CUTS[2], oy * CUTS[2]
                xs = (cx - abs(ox) * r + sx * near, cx + abs(ox) * r + sx * far)
                ys = (cy - abs(oy) * r + sy * near, cy + abs(oy) * r + sy * far)
                column(min(xs), min(ys), max(xs), max(ys), wall_h + PILLAR_OVERSHOOT)

        inner = 5.0 - LINTEL_D
        a = (ox * inner + sx * h, oy * inner + sy * h)
        b = (ox * inner - sx * h, oy * inner - sy * h)
        c = (ox * 5.0 + sx * h, oy * 5.0 + sy * h)
        d = (ox * 5.0 - sx * h, oy * 5.0 - sy * h)
        xs, ys = (a[0], b[0], c[0], d[0]), (a[1], b[1], c[1], d[1])
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        a, b = facing_floor(a, b, (-ox, -oy))
        parts["wall_hi"].upright(a, b, DOOR_TOP, wall_h)
        parts["cap"].flat(x0, y0, x1, y1, wall_h)
        under = [(x0, y1, DOOR_TOP), (x1, y1, DOOR_TOP), (x1, y0, DOOR_TOP), (x0, y0, DOOR_TOP)]
        parts["trim_hi"].quad(under, [(p[0] / TEX_REPEAT, p[1] / TEX_REPEAT) for p in under])


def build_walkmesh(tile):
    """Return vertices, triangles and a surface index per triangle.

    It covers the full tile with no T-junctions. Triangles are made here, not by the
    exporter, because the AABB tree and the face list must use the same triangles."""
    index, verts, tris, mats = {}, [], [], []
    walkable, nonwalk = JOB["floorSurfaceId"], 7
    rects = cell_rects(tile)
    runs = wall_runs(tile)

    # every point a neighbouring face ends on has to be a vertex of this face too
    points = {0.0: set(), WALK_TOP: set()}
    for x0, y0, x1, y1, wall, _ in rects:
        points[WALK_TOP if wall else 0.0].update({(x0, y0), (x1, y0), (x1, y1), (x0, y1)})
    for a, b, _, _ in runs:
        for level in points.values():
            level.update({a, b})

    def vid(p):
        if p not in index:
            index[p] = len(verts)
            verts.append(p)
        return index[p]

    def quad(p0, p1, p2, p3, mat):
        a, b, c, d = vid(p0), vid(p1), vid(p2), vid(p3)
        tris.extend([(a, b, c), (a, c, d)])
        mats.extend([mat, mat])

    def outline(x0, y0, x1, y1, level):
        """Rectangle perimeter, counter-clockwise, through every point lying on it."""
        def along(p, q):
            found = [v for v in level
                     if min(p[0], q[0]) <= v[0] <= max(p[0], q[0])
                     and min(p[1], q[1]) <= v[1] <= max(p[1], q[1]) and v not in (p, q)]
            return [p] + sorted(found, key=lambda v: math.dist(p, v))
        c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        return [v for i in range(4) for v in along(c[i], c[(i + 1) % 4])]

    for x0, y0, x1, y1, wall, _ in rects:
        z = WALK_TOP if wall else 0.0
        mat = nonwalk if wall else walkable
        ring = outline(x0, y0, x1, y1, points[z])
        if len(ring) == 4:
            quad(*[(*p, z) for p in ring], mat)
        else:
            centre = vid(((x0 + x1) / 2, (y0 + y1) / 2, z))
            for i, p in enumerate(ring):
                tris.append((centre, vid((*p, z)), vid((*ring[(i + 1) % len(ring)], z))))
                mats.append(mat)
    for a, b, n, _ in runs:
        a, b = facing_floor(a, b, n)
        quad((*a, 0.0), (*b, 0.0), (*b, WALK_TOP), (*a, WALK_TOP), nonwalk)
    return verts, tris, mats


# --------------------------------------------------------------------------- height tiles

def height_grid(tile, lines=((), ())):
    """lines: further cuts, across and along.

    Split a tile whose ground changes level into cells on one shared grid.

    High ground follows the same rule as Wall: an edge cell is high only if both of its corners
    are, so neighbouring tiles agree. Because every cut runs right across the tile, faces always
    meet at shared points and the walkmesh can't get T-junctions on its surfaces."""
    high = "".join("W" if h == "1" else "F" for h in tile["heights"])
    feature = tile.get("feature")
    solids = tile.get("solids") or []
    extra_x = {"stairs": [STAIR_X0], "lift": [LIFT_X1]}.get(feature, [])
    extra_y = [-STAIR_HALF, STAIR_HALF] if feature in ("stairs", "lift") else []
    for x0, y0, x1, y1 in solids:
        extra_x += [x0, x1]
        extra_y += [y0, y1]
    road = tile.get("roadEdges") or ""
    half = JOB["crossers"][tile["crosser"]]["width"] / 2 if road else 0.0
    if road:
        extra_x += [-half, half]
        extra_y += [-half, half]
    if tile.get("ramp"):
        extra_x.append(STAIR_X0)
    xs, ys = sorted({*CUTS, *extra_x, *lines[0]}), sorted({*CUTS, *extra_y, *lines[1]})

    def on_road(cx, cy, level):
        """A strip runs from each road edge to the middle, on that edge's level only."""
        heights = tile["heights"]
        ends = {"T": (0, 1), "R": (1, 2), "B": (2, 3), "L": (3, 0)}
        reach = {"T": abs(cx) < half and cy > -half, "B": abs(cx) < half and cy < half,
                 "R": abs(cy) < half and cx > -half, "L": abs(cy) < half and cx < half}
        return any(reach[e] and level == (heights[ends[e][0]] == "1" and heights[ends[e][1]] == "1")
                   for e in road)

    cells = {}
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            col, row = sum(cx > c for c in CUTS[1:3]), sum(cy > c for c in CUTS[1:3])
            strip = abs(cy) < STAIR_HALF
            stair = feature == "stairs" and strip and STAIR_X0 < cx < CUTS[2]
            lift = feature == "lift" and strip and CUTS[2] < cx < LIFT_X1
            level = 1 if cell_is_wall(high, col, row) else 0
            ramp = bool(tile.get("ramp")) and abs(cy) < half and STAIR_X0 < cx < CUTS[2]
            cells[i, j] = {
                "rect": (xs[i], ys[j], xs[i + 1], ys[j + 1]),
                "wall": lift or cell_is_wall(tile["corners"], col, row),
                "level": level,
                "stair": stair or ramp, "lift": lift,
                "road": ramp or (bool(road) and on_road(cx, cy, level)),
                "crosser": tile.get("crosser"),
                "ground": cell_ground(tile["corners"], col, row),
                "solid": any(x0 < cx < x1 and y0 < cy < y1 for x0, y0, x1, y1 in solids),
            }
    return xs, ys, cells


def neighbours(xs, ys, cells):
    """Each pair of cells sharing an edge, as (cell, cell, end of edge, end of edge)."""
    for (i, j), cell in cells.items():
        x0, y0, x1, y1 = cell["rect"]
        if (i + 1, j) in cells:
            yield cell, cells[i + 1, j], (x1, y0), (x1, y1)
        if (i, j + 1) in cells:
            yield cell, cells[i, j + 1], (x0, y1), (x1, y1)


def centre(cell):
    x0, y0, x1, y1 = cell["rect"]
    return (x0 + x1) / 2, (y0 + y1) / 2


def toward(source, target):
    """Unit vector along an axis from one neighbouring cell to the other."""
    (sx, sy), (tx, ty) = centre(source), centre(target)
    dx, dy = tx - sx, ty - sy
    return (1 if dx > 0 else -1, 0) if abs(dx) > abs(dy) else (0, 1 if dy > 0 else -1)


def height_step():
    return (JOB.get("heights") or {"step": 0})["step"]


def walk_z(cell, x):
    step = height_step()
    if cell["stair"]:
        return step * (x - STAIR_X0) / (CUTS[2] - STAIR_X0)
    return cell["level"] * step + (WALK_TOP if cell["wall"] or cell["solid"] else 0.0)


def floor_part(cell):
    """Which mesh a walkable cell belongs to. kitx0_lo is drawn with texture x0, and so on."""
    if cell["road"]:
        return f"kitx{cell['crosser']}_lo"
    if cell["ground"] != "F":
        return f"kitt{'abc'.index(cell['ground'])}_lo"
    return "floor"


def soft_pair(one, other):
    """The part whose edge lies over the other where two floors meet at one level. None: they are one, or cut off as with a ruler."""
    if any(c["wall"] or c["solid"] or c["stair"] or c["lift"] for c in (one, other)) or one["level"] != other["level"]:
        return None
    if one["road"] and other["road"]:
        return None             # a road goes on over its bridge
    upper = max(lies_as(one), lies_as(other), key=lambda part: (part != "floor", part))
    return upper if lies_as(one) != lies_as(other) and upper in SOFT else None


def is_liquid(cell):
    return cell["ground"] in LIQUID and not (cell["wall"] or cell["solid"])


def is_bridge(cell):
    return cell["road"] and is_liquid(cell)


def lies_as(cell):
    """Which ground a cell shows. Under a bridge that is the bank"""
    return floor_part({**cell, "road": False}) if is_bridge(cell) else floor_part(cell)


def lay_bridge(parts, whole):
    """The deck where a road goes over a liquid, in the picture of the road, with a parapet at each side"""
    cells = [cell for cell in whole[2].values() if is_bridge(cell)]
    for cell in cells:
        number, liquid = LIQUID[cell["ground"]]
        parts.setdefault(f"kitd{number}_lo" if liquid.get("deck") else floor_part(cell), MeshBuilder()).flat(*cell["rect"], DECK_Z)
    for one, other, a, b in neighbours(*whole):
        if is_bridge(one) == is_bridge(other):
            continue
        deck, beside = (one, other) if is_bridge(one) else (other, one)
        if beside["road"]:
            continue            # there it goes on as a road
        n = toward(deck, beside)
        a, b = facing_floor(a, b, n)
        inner = (-n[0] * PARAPET_W, -n[1] * PARAPET_W)
        stone = parts.setdefault("trim_lo", MeshBuilder())
        stone.upright(a, b, DECK_Z - DECK, DECK_Z + PARAPET_H)
        stone.upright(b, a, DECK_Z, DECK_Z + PARAPET_H, inner)
        stone.ledge(*((x + inner[0], y + inner[1]) for x, y in (a, b)), n, PARAPET_W, DECK_Z + PARAPET_H)


def bed_of(whole):
    """How deep the ground lies at a place in a liquid: a function of x and y, or None if there is none in the tile.

    It goes down from the shore, and where two pieces of it meet in a corner they make a round one. All is settled before the
    next shore across the edge of the tile could matter, so neighbours agree. whole: see height_grid"""
    wet = [cell for cell in whole[2].values() if is_liquid(cell)]
    if not wet:
        return None
    depth = LIQUID[wet[0]["ground"]][1]["depth"]
    shores = [(a, b) for one, other, a, b in neighbours(*whole) if is_liquid(one) != is_liquid(other)]

    def smooth(low, high, x):
        t = min(1.0, max(0.0, (x - low) / (high - low)))
        return t * t * (3 - 2 * t)

    def bed(x, y):
        calm = smooth(0.0, 1.6, 5.0 - max(abs(x), abs(y)))     # the tile beside it may be turned
        stray = WAVES * calm * (math.sin(1.7 * x + 0.6 * y + 0.4) + math.sin(2.3 * y - 0.9 * x + 1.9)) / 2
        far, beside = math.inf, [ROUND, ROUND]      # from the next shore, and from the next one straight to the side and straight ahead
        for (ax, ay), (bx, by) in shores:
            off = max(min(ax, bx) - x, 0.0, x - max(ax, bx)), max(min(ay, by) - y, 0.0, y - max(ay, by))
            far = min(far, math.hypot(*off))
            for way, along in ((0, off[1]), (1, off[0])):
                if along == 0.0 and (ax == bx) == (way == 0):
                    beside[way] = min(beside[way], off[way])
        far = min(far, ROUND - sum((ROUND - one) ** 1.5 for one in beside) ** (1 / 1.5))    # a fuller curve than a circle's: that one still looks like a corner
        return -depth * smooth(*SHORE, far + stray * smooth(0.0, 0.9, far) * smooth(0.0, ROUND, max(beside)))
    return bed


def lay_bed(builder, rect, z, bed, uvs=None):
    """A piece of ground that follows the bed. uvs: for its four corners, if they aren't those of the ground"""
    x0, y0, x1, y1 = rect
    many, rows = (max(1, math.ceil((high - low) / FINE - 0.01)) for low, high in ((x0, x1), (y0, y1)))
    xs, ys = [x0 + (x1 - x0) * i / many for i in range(many + 1)], [y0 + (y1 - y0) * i / rows for i in range(rows + 1)]
    if len({bed(x, y) for x in xs for y in ys}) == 1:
        xs, ys = [x0, x1], [y0, y1]

    def spot(x, y):
        if uvs is None:
            return x / TEX_REPEAT, y / TEX_REPEAT
        s, t = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
        return tuple((a * (1 - s) + b * s) * (1 - t) + (d * (1 - s) + c * s) * t for a, b, c, d in zip(*uvs))
    for left, right in zip(xs, xs[1:]):
        for low, high in zip(ys, ys[1:]):
            four = [(left, low), (right, low), (right, high), (left, high)]
            builder.quad([(x, y, z + bed(x, y)) for x, y in four], [spot(x, y) for x, y in four], smooth=True)


def lay_floor(tile, parts, ground):
    """The floor of a tile, each cell drawn with its own texture. ground(cell): how high it lies.

    Where a road or a plaza with a soft edge ends, the ground beside it goes on below, and strips that one can partly see
    through lie over both. They are cut from the picture of the road itself, see edges.py."""
    grid = height_grid(tile)
    whole, bed = grid[2], bed_of(grid)
    lay_bridge(parts, grid)
    lines = [{}, {}]            # where such edges run: metres across, and metres along, and there from where to where
    for one, other, a, b in neighbours(*height_grid(tile)):
        if soft_pair(one, other):
            up = a[0] == b[0]
            lines[not up].setdefault(a[not up], []).append(sorted((a[up], b[up])))
    half = edges.HALF
    cuts = [[at + side for at in line for side in (-half, half)] + [(one + other) / 2 for one in line for other in line if 0 < other - one < 2 * half] for line in lines]
    cells = height_grid(tile, cuts)[2] if any(lines) else whole
    for cell in cells.values():
        if cell["wall"] or cell["stair"]:
            continue
        x0, y0, x1, y1 = cell["rect"]
        own, z, at = lies_as(cell), ground(cell), centre(cell)
        sunk = bed if is_liquid(cell) else None
        if sunk:
            number, design = LIQUID[cell["ground"]]
            parts.setdefault(f"kitl{number}_lo", MeshBuilder()).flat(*cell["rect"], z - design["level"])

        def lay(part):
            builder = parts.setdefault(part, MeshBuilder())
            lay_bed(builder, cell["rect"], z, sunk) if sunk else builder.flat(*cell["rect"], z)
        near = [min((line for line, runs in lines[way].items() if abs(line - at[way]) < half and any(low - half < at[1 - way] < high + half for low, high in runs)),
                    key=lambda line: abs(line - at[way]), default=None) for way in (0, 1)]
        spots = [[at[way]] * 2 if near[way] is None else [near[way] - 0.001, near[way] + 0.001] for way in (0, 1)]
        meet = [[next(c for c in whole.values() if c["rect"][0] < x < c["rect"][2] and c["rect"][1] < y < c["rect"][3]) for x in spots[0]] for y in spots[1]]
        # who lies in the four quarters around: what isn't floor at this height counts as more of the same
        kinds = [[own if c["wall"] or c["solid"] or c["stair"] or c["level"] != cell["level"] or (c["road"] and cell["road"]) else lies_as(c) for c in row] for row in meet]
        ways = [kinds]
        if not cell["road"] and any(c["road"] and not is_bridge(c) for c in sum(meet, [])) and any(map(is_liquid, sum(meet, []))):
            # at the head of a bridge two edges meet: that of the bank goes on as if there was no road, and on land that of the road as if there was no liquid
            dry = [[lies_as({**c, "road": False}) if c["road"] else kind for c, kind in zip(*row)] for row in zip(meet, kinds)]
            ways = [dry] if sunk else [[[own if is_liquid(c) else kind for c, kind in zip(*row)] for row in zip(meet, kinds)], dry]
        laid = False
        for number, kinds in enumerate(ways):
            upper = max(sum(kinds, []), key=lambda part: (part in SOFT, part))
            over = [[kind == upper for kind in row] for row in kinds]
            count = sum(map(sum, over))
            if count == 4 or upper not in SOFT:
                laid = laid or lay(own) or True
                continue
            row, col = at[1] > spots[1][1] - 0.001, at[0] > spots[0][1] - 0.001
            beside = (kinds[row][not col], kinds[not row][col], kinds[not row][not col])
            laid = laid or lay(own if own != upper else next(k for k in beside if k != upper)) or True
            u, v = (lambda x: (x - near[0] + half) / (2 * half)), (lambda y: (y - near[1] + half) / (2 * half))
            corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            if count == 2 and over[0] == over[1]:       # it runs up, with the road at its right or left
                piece, uvs = "e", [(y / edges.TILE + 0.5, (2 + over[0][0] + u(x)) / 4) for x, y in corners]
            elif count == 2 and over[0][0] == over[0][1]:
                piece, uvs = "e", [(x / edges.TILE + 0.5, (over[0][0] + v(y)) / 4) for x, y in corners]
            else:
                alone = count != 3
                row, col = next((r, c) for r in (0, 1) for c in (0, 1) if over[r][c] == alone)
                piece, uvs = "c", [((1 - col + (0 if alone else 2) + u(x)) / 4, ((1 - row if alone else row) + v(y)) / 2) for x, y in corners]
            strip, high = parts.setdefault(f"{upper[:-3]}{piece}_lo", MeshBuilder()), z + EDGE_Z * (1 + number / 2)
            if sunk:
                lay_bed(strip, cell["rect"], high, sunk, uvs)
            else:
                strip.quad([(x, y, high) for x, y in corners], uvs)


def surface_of(cell):
    if cell["wall"] or cell["solid"]:
        return 7
    if is_bridge(cell) and (deck := JOB["deckSurfaceIds"][LIQUID[cell["ground"]][0]]):
        return deck
    if cell["road"]:
        return JOB["crosserSurfaceIds"][cell["crosser"]]
    if cell["ground"] != "F":
        return JOB["terrainSurfaceIds"]["abc".index(cell["ground"])]
    return JOB["floorSurfaceId"]


def build_painted_geometry(tile):
    """A flat tile drawn the usual way, walls and all, with its floor repainted."""
    parts = build_geometry(tile)
    parts["floor"] = MeshBuilder()
    lay_floor(tile, parts, lambda cell: 0.0)
    return parts


def add_road_ramp(parts, name, half):
    """The road climbing the cliff: one slope, with sides down to the ground."""
    step = height_step()
    x0, x1 = STAIR_X0, CUTS[2]
    top = [(x0, -half, 0.0), (x1, -half, step), (x1, half, step), (x0, half, 0.0)]
    parts.setdefault(name, MeshBuilder()).quad(top, [(p[0] / TEX_REPEAT, p[1] / TEX_REPEAT) for p in top])
    for side in ([(x0, half, 0.0), (x1, half, step), (x1, half, 0.0)],
                 [(x0, -half, 0.0), (x1, -half, 0.0), (x1, -half, step)]):
        parts["stair"].quad(side, [(p[0] / TEX_REPEAT, p[2] / TEX_REPEAT) for p in side])


def build_height_walkmesh(tile):
    """Same result as build_walkmesh, for tiles that change level.

    Cliff faces are split at every height another face stops at, or they'd make T-junctions."""
    xs, ys, cells = height_grid(tile)
    index, verts, tris, mats = {}, [], [], []
    nonwalk = 7

    def vid(p):
        if p not in index:
            index[p] = len(verts)
            verts.append(p)
        return index[p]

    levels = {}
    for cell in cells.values():
        x0, y0, x1, y1 = cell["rect"]
        for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            levels.setdefault(p, set()).add(walk_z(cell, p[0]))

    for cell in cells.values():
        x0, y0, x1, y1 = cell["rect"]
        ring = [vid((x, y, walk_z(cell, x))) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        mat = surface_of(cell)
        tris.extend([(ring[0], ring[1], ring[2]), (ring[0], ring[2], ring[3])])
        mats.extend([mat, mat])

    def add_face(p, q, r, n):
        ux, uy, uz = (q[k] - p[k] for k in range(3))
        vx, vy, vz = (r[k] - p[k] for k in range(3))
        facing = (uy * vz - uz * vy) * n[0] + (uz * vx - ux * vz) * n[1]
        tris.append((vid(p), vid(q), vid(r)) if facing > 0 else (vid(p), vid(r), vid(q)))
        mats.append(nonwalk)

    for first, second, a, b in neighbours(xs, ys, cells):
        za = sorted((walk_z(first, a[0]), walk_z(second, a[0])))
        zb = sorted((walk_z(first, b[0]), walk_z(second, b[0])))
        if za[0] == za[1] and zb[0] == zb[1]:
            continue
        upper_first = walk_z(first, a[0]) + walk_z(first, b[0]) > walk_z(second, a[0]) + walk_z(second, b[0])
        n = toward(first, second) if upper_first else toward(second, first)
        side_a = [z for z in sorted(levels[a]) if za[0] <= z <= za[1]]
        side_b = [z for z in sorted(levels[b]) if zb[0] <= z <= zb[1]]
        i = k = 0
        while i < len(side_a) - 1 or k < len(side_b) - 1:
            low_a, low_b = (*a, side_a[i]), (*b, side_b[k])
            if k == len(side_b) - 1 or (i < len(side_a) - 1 and side_a[i + 1] <= side_b[k + 1]):
                i += 1
                add_face(low_a, low_b, (*a, side_a[i]), n)
            else:
                k += 1
                add_face(low_a, low_b, (*b, side_b[k]), n)
    return verts, tris, mats


def add_stairs(parts):
    """Steps climbing the cliff. The walkmesh under them is one smooth slope."""
    step = JOB["heights"]["step"]
    count = max(4, round(step / STEP_RISE))
    run = (CUTS[2] - STAIR_X0) / count
    h = STAIR_HALF
    for i in range(count):
        x0, x1 = STAIR_X0 + i * run, STAIR_X0 + (i + 1) * run
        z0, z1 = step * i / count, step * (i + 1) / count
        parts["stair"].flat(x0, -h, x1, h, z1)
        parts["stair"].upright((x0, h), (x0, -h), z0, z1)
        parts["stair"].upright((x1, h), (x0, h), 0.0, z1)
        parts["stair"].upright((x0, -h), (x1, -h), 0.0, z1)


def add_lift(parts, top):
    """Booth and shaft. Each door has a real opening, so nothing sits in the doorway when it's
    open: the low door leads in through the cliff, the high door through the far side of the booth."""
    step = JOB["heights"]["step"]
    x0, x1, h, outer = CUTS[2], LIFT_X1, DOOR_HALF, STAIR_HALF

    def face(part, a, b, n, z0, z1):
        if z1 > z0:
            parts[part].upright(*facing_floor(a, b, n), z0, z1)

    # outside, in three strips, leaving the door opening uncovered
    for y0, y1, low_from, high_from in ((-outer, -h, 0.0, step), (h, outer, 0.0, step),
                                        (-h, h, DOOR_TOP, step + DOOR_TOP)):
        a, b = (x0, y0), (x0, y1)
        face("cliff", a, b, (-1, 0), low_from, step)
        face("wall_hi", a, b, (-1, 0), max(step, low_from), top)
        face("wall_hi", (x1, y0), (x1, y1), (1, 0), high_from, top)

    # inside the shaft, facing inwards
    roof = step + DOOR_TOP
    for y, n in ((h, (0, -1)), (-h, (0, 1))):
        face("shaft_lo", (x0, y), (x1, y), n, 0.0, step)
        face("shaft_hi", (x0, y), (x1, y), n, step, roof)
    # back walls stand off the outer faces, because two faces in one plane render black
    near, far = x0 + SHAFT_WALL, x1 - SHAFT_WALL
    face("shaft_lo", (far, -h), (far, h), (-1, 0), 0.0, step)
    face("shaft_lo", (near, -h), (near, h), (1, 0), DOOR_TOP, step)
    face("shaft_hi", (near, -h), (near, h), (1, 0), max(step, DOOR_TOP), roof)
    parts["shaft_lo"].flat(x0, -h, x1, h, 0.0)
    parts["shaft_lo"].flat(far, -h, x1, h, step)      # sill of the high door

    def ceiling(part, xa, xb, z):
        under = [(xa, h, z), (xb, h, z), (xb, -h, z), (xa, -h, z)]
        parts[part].quad(under, [(p[0] / TEX_REPEAT, p[1] / TEX_REPEAT) for p in under])

    ceiling("shaft_lo", x0, near, DOOR_TOP)           # head of the low door
    ceiling("shaft_hi", x0, x1, roof)


def add_door_frame(parts, x, z, out, part="trim_lo"):
    """Two posts and a lintel around a hook on a wall running along y. out is +1 or -1 in x."""
    h = DOOR_HALF
    near, far = sorted((x, x + out * FRAME_D))

    def box(y0, y1, z0, z1):
        ring = [(near, y0), (far, y0), (far, y1), (near, y1)]
        for i in range(4):
            parts[part].upright(ring[i], ring[(i + 1) % 4], z0, z1)
        parts[part].flat(near, y0, far, y1, z1)

    box(-h - FRAME_W, -h - FRAME_PROUD, z, z + FRAME_TOP)
    box(h + FRAME_PROUD, h + FRAME_W, z, z + FRAME_TOP)
    box(-h - FRAME_PROUD, h + FRAME_PROUD, z + DOOR_TOP, z + FRAME_TOP)


def add_kit_wall(parts, material, a, b, z0, z1):
    """Upright face split at the fade height. Its front faces right of a->b."""
    for low, high, suffix in ((z0, min(z1, SPLIT_Z), "lo"), (max(z0, SPLIT_Z), z1, "hi")):
        if high > low:
            parts[f"kit{material}_{suffix}"].upright(a, b, low, high)


def kit_part(material, z):
    return f"kit{material}_{'hi' if z > SPLIT_Z else 'lo'}"


def flat_uvs(pts):
    return [(p[0] / TEX_REPEAT, p[1] / TEX_REPEAT) for p in pts]


def add_kit_opening(parts, material, a, b, z0, z1, offset):
    """A face with a real doorway cut in it: side strips, a lintel, and a recess behind."""
    h = DOOR_HALF
    length = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    out = (uy, -ux)                                   # upright() faces right of a->b
    t = length / 2 + offset * (ux + uy)               # offset runs along +x or +y
    left = (a[0] + ux * (t - h), a[1] + uy * (t - h))
    right = (a[0] + ux * (t + h), a[1] + uy * (t + h))
    add_kit_wall(parts, material, a, left, z0, z1)
    add_kit_wall(parts, material, right, b, z0, z1)
    add_kit_wall(parts, material, left, right, z0 + DOOR_TOP, z1)

    back_left = (left[0] - out[0] * DOOR_RECESS, left[1] - out[1] * DOOR_RECESS)
    back_right = (right[0] - out[0] * DOOR_RECESS, right[1] - out[1] * DOOR_RECESS)
    add_kit_wall(parts, "trim", left, back_left, z0, z0 + DOOR_TOP)
    add_kit_wall(parts, "trim", back_right, right, z0, z0 + DOOR_TOP)
    add_kit_wall(parts, "trim", back_left, back_right, z0, z0 + DOOR_TOP)
    xs = (left[0], right[0], back_left[0], back_right[0])
    ys = (left[1], right[1], back_left[1], back_right[1])
    parts["kittrim_lo"].flat(min(xs), min(ys), max(xs), max(ys), z0 + 0.01)
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    under = [(x0, y1, z0 + DOOR_TOP), (x1, y1, z0 + DOOR_TOP), (x1, y0, z0 + DOOR_TOP), (x0, y0, z0 + DOOR_TOP)]
    parts["kittrim_hi"].quad(under, flat_uvs(under))

    # a frame proud of the wall, clear of the opening
    middle = ((left[0] + right[0]) / 2 + out[0] * FRAME_D / 2, (left[1] + right[1]) / 2 + out[1] * FRAME_D / 2)
    along_x = abs(ux) > 0.5

    def frame(shift, along, z, height):
        add_kit_box(parts, {
            "x": middle[0] + ux * shift, "y": middle[1] + uy * shift, "z": z, "height": height, "material": "trim",
            "width": along if along_x else FRAME_D, "depth": FRAME_D if along_x else along,
        }, {})

    post = FRAME_W - FRAME_PROUD
    for side in (-1, 1):
        frame(side * (h + FRAME_PROUD + post / 2), post, z0, FRAME_TOP)
    frame(0.0, 2 * (h + FRAME_PROUD), z0 + DOOR_TOP, FRAME_TOP - DOOR_TOP)


def add_kit_box(parts, part, doors):
    x0, x1 = part["x"] - part["width"] / 2, part["x"] + part["width"] / 2
    y0, y1 = part["y"] - part["depth"] / 2, part["y"] + part["depth"] / 2
    z0 = part["z"]
    z1 = z0 + part["height"]
    material = part["material"]
    sides = {"S": ((x0, y0), (x1, y0)), "E": ((x1, y0), (x1, y1)),
             "N": ((x1, y1), (x0, y1)), "W": ((x0, y1), (x0, y0))}
    for side, (a, b) in sides.items():
        if side in doors:
            add_kit_opening(parts, material, a, b, z0, z1, doors[side])
        else:
            add_kit_wall(parts, material, a, b, z0, z1)
    parts[kit_part(material, z1)].flat(x0, y0, x1, y1, z1)
    if z0 > 0:
        under = [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]
        parts[kit_part(material, z0)].quad(under, flat_uvs(under))


def add_kit_cylinder(parts, part):
    """Also makes cones and tapered trunks, because the two radii can differ."""
    n, x, y, z0 = part["sides"], part["x"], part["y"], part["z"]
    z1 = z0 + part["height"]
    r0, r1 = part["radius"], part["radiusTop"]
    name = kit_part(part["material"], z1)
    ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    around = 2 * math.pi * max(r0, r1) / n / TEX_REPEAT
    for i in range(n):
        (ax, ay), (bx, by) = ring[i], ring[i + 1]
        pts = [(x + ax * r0, y + ay * r0, z0), (x + bx * r0, y + by * r0, z0),
               (x + bx * r1, y + by * r1, z1), (x + ax * r1, y + ay * r1, z1)]
        uvs = [(i * around, z0 / TEX_REPEAT), ((i + 1) * around, z0 / TEX_REPEAT),
               ((i + 1) * around, z1 / TEX_REPEAT), (i * around, z1 / TEX_REPEAT)]
        if r1 == 0:
            pts, uvs = pts[:3], uvs[:3]
        elif r0 == 0:
            pts, uvs = pts[1:], uvs[1:]
        parts[name].quad(pts, uvs)
    if r1 > 0:
        top = [(x + c * r1, y + s * r1, z1) for c, s in ring[:n]]
        parts[name].quad(top, flat_uvs(top))
    if r0 > 0 and z0 > 0:
        under = [(x + c * r0, y + s * r0, z0) for c, s in reversed(ring[:n])]
        parts[name].quad(under, flat_uvs(under))


def add_kit_roof(parts, part):
    """Gable roof. Built with its ridge along x, then turned if the ridge runs along y."""
    grow = part["overhang"]
    across_x = part["ridge"] == "x"
    half_long = (part["width"] if across_x else part["depth"]) / 2 + grow
    half_wide = (part["depth"] if across_x else part["width"]) / 2 + grow
    z0 = part["z"]
    z1 = z0 + part["height"]

    def place(u, v, z):
        return (part["x"] + u, part["y"] + v, z) if across_x else (part["x"] - v, part["y"] + u, z)

    def face(name, corners):
        pts = [place(*c) for c in corners]
        slope = [(c[0] / TEX_REPEAT, (abs(c[1]) + c[2]) / TEX_REPEAT) for c in corners]
        parts[name].quad(pts, slope)

    name = kit_part(part["material"], z1)
    a, w = half_long, half_wide
    face(name, [(-a, -w, z0), (a, -w, z0), (a, 0, z1), (-a, 0, z1)])
    face(name, [(a, w, z0), (-a, w, z0), (-a, 0, z1), (a, 0, z1)])
    face(name, [(-a, w, z0), (-a, -w, z0), (-a, 0, z1)])
    face(name, [(a, -w, z0), (a, w, z0), (a, 0, z1)])
    face(name, [(-a, w, z0), (a, w, z0), (a, -w, z0), (-a, -w, z0)])


def add_kit_model(parts, part):
    """An imported model, moved, turned and scaled. Split at the fade height, like the walls."""
    turn, size = math.radians(part["turn"]), part["scale"]
    c, s = math.cos(turn) * size, math.sin(turn) * size
    for key, faces in MODELS[part["file"]].items():
        for corners, smooth in faces:
            points = [(part["x"] + c * x - s * y, part["y"] + s * x + c * y, part["z"] + z * size, u, v) for x, y, z, u, v in corners]
            low, high = min(p[2] for p in points), max(p[2] for p in points)
            pieces = [("lo", points)] if high <= SPLIT_Z else [("hi", points)] if low >= SPLIT_Z else [
                ("lo", clip_axis(points, 2, SPLIT_Z, False)), ("hi", clip_axis(points, 2, SPLIT_Z, True))]
            for suffix, piece in pieces:
                if len(piece) >= 3:
                    parts[f"kit{key}_{suffix}"].quad([p[:3] for p in piece], [p[3:] for p in piece], smooth)


def build_feature(index):
    """All of one feature as meshes in group coordinates. Tiles cut their share from this."""
    if index in FEATURE_MESHES:
        return FEATURE_MESHES[index]
    feature = JOB["features"][index]
    parts = defaultdict(MeshBuilder)
    doors = {}
    for door in feature.get("doors") or []:
        doors.setdefault(door["part"], {})[door["side"]] = door["offset"]
    for number, part in enumerate(feature["parts"]):
        if part["shape"] == "box":
            add_kit_box(parts, part, doors.get(number, {}))
        elif part["shape"] == "cylinder":
            add_kit_cylinder(parts, part)
        elif part["shape"] == "roof":
            add_kit_roof(parts, part)
        elif part["shape"] == "model":
            add_kit_model(parts, part)
    FEATURE_MESHES[index] = parts
    return parts


def clip_axis(points, axis, limit, keep_above):
    """Cut a convex face at one plane. Each point is (x, y, z, u, v)."""
    kept = []
    for i, p in enumerate(points):
        q = points[(i + 1) % len(points)]
        p_in = p[axis] >= limit if keep_above else p[axis] <= limit
        q_in = q[axis] >= limit if keep_above else q[axis] <= limit
        if p_in:
            kept.append(p)
        if p_in != q_in:
            t = (limit - p[axis]) / (q[axis] - p[axis])
            kept.append(tuple(limit if k == axis else p[k] + t * (q[k] - p[k]) for k in range(5)))
    return kept


def clip_face(points, x0, y0, x1, y1):
    """Cut a convex face to a rectangle."""
    for axis, limit, keep_above in ((0, x0, True), (0, x1, False), (1, y0, True), (1, y1, False)):
        points = clip_axis(points, axis, limit, keep_above)
        if len(points) < 3:
            return []
    # a face lying exactly on a seam belongs to the tile on its low side, or it would be drawn twice
    if all(p[0] == x0 for p in points) or all(p[1] == y0 for p in points):
        return []
    return points


def kit_parts(tile):
    """This tile's share of its feature, moved to tile coordinates."""
    cx = (tile["col"] - (tile["cols"] - 1) / 2) * 10.0
    cy = (tile["row"] - (tile["rows"] - 1) / 2) * 10.0
    out = {}
    for name, builder in build_feature(tile["featureIndex"]).items():
        mesh = MeshBuilder()
        for face, smooth in zip(builder.faces, builder.smooth):
            points = [(*builder.verts[i], *builder.uvs[i]) for i in face]
            clipped = clip_face(points, cx - 5.0, cy - 5.0, cx + 5.0, cy + 5.0)
            for i in range(1, len(clipped) - 1):
                tri = (clipped[0], clipped[i], clipped[i + 1])
                mesh.quad([(p[0] - cx, p[1] - cy, p[2]) for p in tri], [(p[3], p[4]) for p in tri], smooth)
        out[name] = mesh
    return out


def build_height_geometry(tile):
    """Same parts as build_geometry, plus cliff faces and any feature."""
    g = JOB["geometry"]
    step, wall_h = height_step(), g["wallHeight"]
    parts = {k: MeshBuilder() for k in ("floor", "wall_lo", "wall_hi", "trim_lo", "trim_hi", "cap",
                                        "glow", "cliff", "stair", "shaft_lo", "shaft_hi")}
    xs, ys, cells = height_grid(tile)

    def ground(cell):
        return cell["level"] * step

    def top(cell):
        return ground(cell) + (wall_h if cell["wall"] else 0.0)

    for cell in cells.values():
        if cell["wall"] and not cell["stair"]:
            parts["cap"].flat(*cell["rect"], top(cell))
    lay_floor(tile, parts, ground)

    def wall_face(a, b, n, base, upper, full):
        """Dressed like a flat tile's wall when it stands on a floor at its own level."""
        split = min(base + max(SPLIT_Z, g["plinthHeight"] + 0.1), upper - g["corniceHeight"] - 0.1)
        if not full:
            parts["wall_lo"].upright(a, b, base, split)
            parts["wall_hi"].upright(a, b, split, upper)
            return
        plinth = (n[0] * g["plinthDepth"], n[1] * g["plinthDepth"])
        cornice = (n[0] * g["corniceDepth"], n[1] * g["corniceDepth"])
        parts["trim_lo"].upright(a, b, base, base + g["plinthHeight"], plinth)
        parts["trim_lo"].ledge(a, b, n, g["plinthDepth"], base + g["plinthHeight"])
        parts["wall_lo"].upright(a, b, base + g["plinthHeight"], split)
        parts["wall_hi"].upright(a, b, split, upper - g["corniceHeight"])
        parts["trim_hi"].upright(a, b, upper - g["corniceHeight"], upper, cornice)
        parts["trim_hi"].ledge(a, b, n, g["corniceDepth"], upper)
        if g["glowStrip"]:
            z = base + g["glowStrip"]["height"]
            parts["glow"].upright(a, b, z - GLOW_H / 2, z + GLOW_H / 2, (n[0] * GLOW_D, n[1] * GLOW_D))

    def cliff_face(a, b, n, low, high, dressed, on_floor):
        parts["cliff"].upright(a, b, low, high)
        if not dressed:
            return
        rim = min(g["corniceHeight"], (high - low) / 2)
        lip = (n[0] * g["corniceDepth"], n[1] * g["corniceDepth"])
        parts["trim_lo"].upright(a, b, high - rim, high, lip)
        parts["trim_lo"].ledge(a, b, n, g["corniceDepth"], high)
        if on_floor:
            foot = (n[0] * g["plinthDepth"], n[1] * g["plinthDepth"])
            parts["trim_lo"].upright(a, b, low, low + g["plinthHeight"], foot)
            parts["trim_lo"].ledge(a, b, n, g["plinthDepth"], low + g["plinthHeight"])

    for first, second, a, b in neighbours(xs, ys, cells):
        if first["stair"] or second["stair"] or top(first) == top(second):
            continue
        upper, lower = (first, second) if top(first) > top(second) else (second, first)
        n = toward(upper, lower)
        if upper["lift"] and n[0]:
            continue    # add_lift builds the two door faces, with their openings
        a, b = facing_floor(a, b, n)
        dressed = not (upper["lift"] or lower["lift"])
        floor_below = not lower["wall"]
        if ground(upper) > top(lower):
            cliff_face(a, b, n, top(lower), ground(upper), dressed and floor_below, floor_below)
        if upper["wall"]:
            base = max(ground(upper), top(lower))
            if floor_below:
                wall_face(a, b, n, base, top(upper), dressed and base == ground(upper) == ground(lower))
            else:   # a raised wall above a lower one looks out over its top, not over floor
                parts["cliff"].upright(a, b, base, top(upper))

    feature = tile.get("feature")
    if feature == "stairs":
        add_stairs(parts)
    if feature == "lift":
        add_lift(parts, step + wall_h)
        add_door_frame(parts, CUTS[2], 0.0, -1)
        add_door_frame(parts, LIFT_X1, step, 1, "trim_hi")
    if feature == "group":
        parts.update(kit_parts(tile))
    if tile.get("ramp"):
        add_road_ramp(parts, f"kitx{tile['crosser']}_lo", JOB["crossers"][tile["crosser"]]["width"] / 2)
    return parts


# --------------------------------------------------------------------------- blender objects

def add_mesh(name, builder, material, parent, collection):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(builder.verts, [], builder.faces)
    uv = mesh.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", [c for pair in builder.uvs for c in pair])
    mesh.materials.append(material)
    if any(builder.smooth):
        mesh.polygons.foreach_set("use_smooth", builder.smooth)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    collection.objects.link(obj)


def add_light(name, z, radius, color, parent, collection):
    lamp = bpy.data.lights.new(name, "POINT")
    lamp.color = color
    lamp.energy = 1.0
    lamp.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, lamp)
    obj.location = (0.0, 0.0, z)
    obj.parent = parent
    obj.hide_render = True
    collection.objects.link(obj)
    return nwn_mdl.light(name, parent.name, (0.0, 0.0, z), radius, color)


def add_dummy(name, location, parent, collection, facing=0.0):
    obj = bpy.data.objects.new(name, None)
    obj.location = location
    obj.rotation_euler = (0.0, 0.0, math.radians(facing))
    obj.parent = parent
    collection.objects.link(obj)
    return nwn_mdl.dummy(name, parent.name, location, facing)


def add_walkmesh(name, tile, parent, collection):
    verts, tris, mats = build_height_walkmesh(tile) if tile.get("heights") else build_walkmesh(tile)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], tris)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    obj.hide_render = True
    obj.hide_set(False)
    collection.objects.link(obj)
    obj.display_type = "WIRE"
    return nwn_mdl.walkmesh(name, parent.name, verts, tris, mats)


def source_light_spots(tile):
    """Flame positions for the area's source light setting, kept close to a wall."""
    runs = wall_runs(tile)
    spots = []
    for a, b, n, _ in runs[:2]:
        spots.append(((a[0] + b[0]) / 2 + n[0] * 0.4, (a[1] + b[1]) / 2 + n[1] * 0.4, 3.1))
    while len(spots) < 2:
        spots.append((0.0, 0.0, 3.1))
    return spots


def build_tile(key, tile, materials, column):
    """Return the collection to show it, and the model's nodes: the walkmesh first."""
    name = f"{JOB['prefix']}_{key}_01"
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    root = bpy.data.objects.new(name, None)
    root.location = (column * 12.0, 0.0, 0.0)   # root position is not exported
    collection.objects.link(root)
    collection.instance_offset = root.location

    # stock lifts the lights on tiles that change level, by about one step
    nodes = []
    lift = height_step() if "1" in (tile.get("heights") or "") else 0.0
    nodes.append(add_light(f"{name}ml1", 5.0 + lift, 14.0, (0.0, 0.0, 0.0), root, collection))
    nodes.append(add_light(f"{name}ml2", 4.0 + lift, 5.0, (0.0039, 0.0039, 0.0039), root, collection))
    spot1, spot2 = source_light_spots(tile)
    nodes.append(add_dummy(f"{name}sl1", spot1, root, collection))
    nodes.append(add_dummy(f"{name}sl2", spot2, root, collection))
    for number, door in enumerate(tile["doors"], 1):
        hook = JOB["doorHooks"][door]
        nodes.append(add_dummy(f"{name}_D{number:02d}", (hook["x"], hook["y"], 0.0), root, collection, hook["orientation"]))
    for number, hook in enumerate(tile.get("hooks") or [], len(tile["doors"]) + 1):
        z = hook["level"] * height_step()
        nodes.append(add_dummy(f"{name}_D{number:02d}", (hook["x"], hook["y"], z), root, collection, hook["orientation"]))

    material_for = {"floor": "floor", "wall_lo": "wall", "wall_hi": "wall",
                    "trim_lo": "trim", "trim_hi": "trim", "cap": "cap", "glow": "glow",
                    "cliff": "wall", "stair": "trim", "shaft_lo": "trim", "shaft_hi": "trim"}
    if tile.get("painted"):
        geometry = build_painted_geometry(tile)
    else:
        geometry = build_height_geometry(tile) if tile.get("heights") else build_geometry(tile)
    for part, builder in geometry.items():
        if builder.faces:
            material = material_for.get(part) or part[3:].split("_")[0]   # kitwall_lo uses wall
            if material in COVERS:      # the edges of the picture lie on the edges of the tile
                less = TEX_REPEAT / COVERS[material]
                builder.uvs = [(u * less + less, v * less + less) for u, v in builder.uvs]
            add_mesh(f"{name}_{part}", builder, materials[material], root, collection)
            game = JOB["terrains"][int(material[1:])]["liquid"].get("game") if material in FLUID else None
            nodes.append(nwn_mdl.mesh(f"{name}_{part}", name, game or f"{JOB['prefix']}_{material}", builder.verts, builder.faces, builder.uvs,
                                      part.endswith("_hi") or part == "cap", material in GLOWING, builder.smooth,
                                      seen_through=f"kit{material[:-1]}_lo" in SOFT, turns=material in FLUID))
    return collection, [add_walkmesh(f"{name}_wg", tile, root, collection), *nodes]


def export_tile(name, nodes, folder):
    for ending, data in (("mdl", nwn_mdl.model(name, nodes)), ("wok", nwn_mdl.wok(name, nodes[0]))):
        with open(os.path.join(folder, f"{name}.{ending}"), "wb") as f:
            f.write(data)


# --------------------------------------------------------------------------- previews

def find_tile(target, doors, roads=""):
    """Pick a tile and its counter-clockwise quarter turns for corners and door or road edges."""
    wanted = [edge in doors or edge in roads for edge in "TRBL"]
    for key, tile in JOB["tiles"].items():
        if tile.get("feature") or "1" in (tile.get("heights") or ""):
            continue
        made = tile["doors"] + (tile.get("roadEdges") or "")
        if bool(roads) != bool(tile.get("roadEdges")):
            continue
        have = [edge in made for edge in "TRBL"]
        for turns in range(4):
            if all(target[i] == tile["corners"][(i + turns) % 4] and wanted[i] == have[(i + turns) % 4]
                   for i in range(4)):
                return key, turns
    raise ValueError(f"no tile for corners {target} with doors {doors}")


def render_settings(scene, width, height, path):
    if QUICK:
        engines = scene.render.bl_rna.properties["engine"].enum_items.keys()
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = 16
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 48
        scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = path
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.view_settings.view_transform = "Standard"


def set_world(scene, strength):
    world = bpy.data.worlds.new(scene.name)
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.78, 0.9, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = strength
    scene.world = world


def add_camera(scene, target, distance, pitch, yaw, lens=50):
    cam = bpy.data.objects.new(f"{scene.name}_camera", bpy.data.cameras.new(f"{scene.name}_camera"))
    cam.data.lens = lens
    cam.data.clip_end = 1000
    scene.collection.objects.link(cam)
    p, y = math.radians(pitch), math.radians(yaw)
    cam.location = (target[0] + distance * math.cos(p) * math.sin(y),
                    target[1] - distance * math.cos(p) * math.cos(y),
                    target[2] + distance * math.sin(p))
    cam.rotation_euler = (math.pi / 2 - p, 0.0, y)
    scene.camera = cam


def add_sun(scene, strength):
    sun = bpy.data.objects.new(f"{scene.name}_sun", bpy.data.lights.new(f"{scene.name}_sun", "SUN"))
    sun.data.energy = strength
    sun.data.angle = math.radians(20)
    sun.rotation_euler = (math.radians(40), 0.0, math.radians(-35))
    scene.collection.objects.link(sun)


def build_demo_scene(collections, out_dir):
    demo_map = JOB["demoMap"]
    scene = bpy.data.scenes.new("Demo")
    set_world(scene, 0.42 if JOB["interior"] else 0.8)
    add_sun(scene, 0.35 if JOB["interior"] else 2.0)
    rows, cols = len(demo_map) - 1, len(demo_map[0]) - 1
    for r in range(rows):
        for c in range(cols):
            target = (demo_map[r][c], demo_map[r][c + 1], demo_map[r + 1][c + 1], demo_map[r + 1][c])
            key, turns = find_tile(target, JOB["demoDoors"].get(f"{r},{c}", ""))
            inst = bpy.data.objects.new(f"demo_{r}_{c}", None)
            inst.instance_type = "COLLECTION"
            inst.instance_collection = collections[key]
            inst.location = (c * 10.0, -r * 10.0, 0.0)
            inst.rotation_euler = (0.0, 0.0, turns * math.pi / 2)
            scene.collection.objects.link(inst)
            if JOB["interior"] and "F" in target:
                glow = bpy.data.objects.new(f"torch_{r}_{c}", bpy.data.lights.new(f"torch_{r}_{c}", "POINT"))
                glow.data.energy = 170
                glow.data.color = (1.0, 0.8, 0.6)
                glow.data.shadow_soft_size = 0.5
                glow.location = (c * 10.0, -r * 10.0, 3.6)
                scene.collection.objects.link(glow)
    add_camera(scene, ((cols - 1) * 5.0, -(rows - 1) * 5.0 - 4.0, 0.0), 125, 58, 12)
    render_settings(scene, 1600, 1000, os.path.join(out_dir, "preview_demo_layout.jpg"))
    return scene


def find_height_tile(terrain, levels, only=None):
    """Pick a tile and its quarter turns. All-high corners use the flat tile, lifted by the game."""
    base = min(levels)
    relative = "".join(str(int(h) - int(base)) for h in levels)
    for key, tile in JOB["tiles"].items():
        if (only and key != only) or (not only and (tile.get("feature") or tile.get("roadEdges"))) or tile["doors"]:
            continue
        heights = tile.get("heights") or "0000"
        for turns in range(4):
            if all(terrain[i] == tile["corners"][(i + turns) % 4] and relative[i] == heights[(i + turns) % 4]
                   for i in range(4)):
                return key, turns, int(base)
    raise ValueError(f"no tile for corners {terrain} at levels {levels}")


def build_height_demo(collections, out_dir):
    demo = JOB["heightDemo"]
    terrain, levels = demo["terrain"], demo["levels"]
    scene = bpy.data.scenes.new("Heights")
    set_world(scene, 0.42 if JOB["interior"] else 0.8)
    add_sun(scene, 0.9 if JOB["interior"] else 2.0)
    rows, cols = len(terrain) - 1, len(terrain[0]) - 1
    step = JOB["heights"]["step"]
    for r in range(rows):
        for c in range(cols):
            corners = "".join(grid[r + dr][c + dc] for grid in [terrain] for dr, dc in ((0, 0), (0, 1), (1, 1), (1, 0)))
            heights = "".join(levels[r + dr][c + dc] for dr, dc in ((0, 0), (0, 1), (1, 1), (1, 0)))
            key, turns, base = find_height_tile(corners, heights, demo["features"].get(f"{r},{c}"))
            inst = bpy.data.objects.new(f"height_{r}_{c}", None)
            inst.instance_type = "COLLECTION"
            inst.instance_collection = collections[key]
            inst.location = (c * 10.0, -r * 10.0, base * step)
            inst.rotation_euler = (0.0, 0.0, turns * math.pi / 2)
            scene.collection.objects.link(inst)
    add_camera(scene, ((cols - 1) * 5.0, -(rows - 1) * 5.0, 2.0), 75, 38, 18)
    render_settings(scene, 1600, 1000, os.path.join(out_dir, "preview_heights.jpg"))
    return scene


def render_height_sheet(collections, out_dir):
    """Every height tile side by side, large enough to judge each one."""
    keys = [k for k, t in JOB["tiles"].items() if "1" in (t.get("heights") or "")]
    per_row = 6
    scene = bpy.data.scenes.new("HeightTiles")
    set_world(scene, 0.55)
    add_sun(scene, 1.6)
    for n, key in enumerate(keys):
        inst = bpy.data.objects.new(f"sheet_{key}", None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = collections[key]
        inst.location = ((n % per_row) * 14.0, -(n // per_row) * 14.0, 0.0)
        scene.collection.objects.link(inst)
    rows = (len(keys) + per_row - 1) // per_row
    add_camera(scene, ((per_row - 1) * 7.0, -(rows - 1) * 7.0, 0.0), 120, 50, 15)
    render_settings(scene, 1800, 1100, os.path.join(out_dir, "preview_height_tiles.jpg"))
    bpy.ops.render.render(write_still=True, scene=scene.name)


def render_height_previews(scene, collections, out_dir):
    """The overview, then each feature up close, because steps and doors vanish at a distance."""
    bpy.ops.render.render(write_still=True, scene=scene.name)
    step = JOB["heights"]["step"]
    views = (("stairs", (10.0, -20.0, 2.0), 26, 24, -30), ("lift", (50.0, -20.0, 2.0), 26, 24, 25),
             ("lift_top", (46.0, -20.0, step + 1.5), 16, 18, -70))
    for name, target, distance, pitch, yaw in views:
        add_camera(scene, target, distance, pitch, yaw)
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.jpg")
        bpy.ops.render.render(write_still=True, scene=scene.name)
    render_height_sheet(collections, out_dir)


def render_street_previews(collections, out_dir):
    """The sample street map, then every road tile on its own."""
    demo = JOB["streetDemo"]
    roads = demo["roads"]
    known = "WF" + "abc"[:len(JOB.get("terrains") or [])]
    terrain = ["".join(c if c in known else "F" for c in row) for row in demo["terrain"]]
    scene = bpy.data.scenes.new("Streets")
    set_world(scene, 0.6)
    add_sun(scene, 1.6)
    rows, cols = len(roads), len(roads[0])

    def road_at(r, c):
        return 0 <= r < rows and 0 <= c < cols and roads[r][c] == "#"

    for r in range(rows):
        for c in range(cols):
            corners = terrain[r][c] + terrain[r][c + 1] + terrain[r + 1][c + 1] + terrain[r + 1][c]
            edges = ""
            if road_at(r, c):
                near = {"T": (r - 1, c), "R": (r, c + 1), "B": (r + 1, c), "L": (r, c - 1)}
                edges = "".join(e for e, spot in near.items() if road_at(*spot))
            key, turns = find_tile(corners, "", edges)
            inst = bpy.data.objects.new(f"street_{r}_{c}", None)
            inst.instance_type = "COLLECTION"
            inst.instance_collection = collections[key]
            inst.location = (c * 10.0, -r * 10.0, 0.0)
            inst.rotation_euler = (0.0, 0.0, turns * math.pi / 2)
            scene.collection.objects.link(inst)
    add_camera(scene, ((cols - 1) * 5.0, -(rows - 1) * 5.0, 0.0), 95, 52, 12)
    render_settings(scene, 1600, 1000, os.path.join(out_dir, "preview_streets.jpg"))
    bpy.ops.render.render(write_still=True, scene=scene.name)

    ramp = next((k for k, t in JOB["tiles"].items() if t.get("ramp")), None)
    if ramp:
        straight = next(k for k, t in JOB["tiles"].items() if t.get("roadEdges") == "TB")
        plain_cliff = next(k for k, t in JOB["tiles"].items() if t.get("heights") == "0110" and not t.get("feature") and not t.get("roadEdges") and t["corners"] == "FFFF")
        scene = bpy.data.scenes.new("RoadRamp")
        set_world(scene, 0.6)
        add_sun(scene, 1.6)
        step = height_step()
        layout = [(straight, -1, 0, 0.0, 1), (ramp, 0, 0, 0.0, 0), (straight, 1, 0, step, 1),
                  (plain_cliff, 0, 1, 0.0, 0), (plain_cliff, 0, -1, 0.0, 0)]
        for n, (key, x, y, z, turns) in enumerate(layout):
            inst = bpy.data.objects.new(f"ramp_{n}", None)
            inst.instance_type = "COLLECTION"
            inst.instance_collection = collections[key]
            inst.location = (x * 10.0, y * 10.0, z)
            inst.rotation_euler = (0.0, 0.0, turns * math.pi / 2)
            scene.collection.objects.link(inst)
        add_camera(scene, (0.0, 0.0, 2.0), 34, 30, -25)
        render_settings(scene, 1200, 800, os.path.join(out_dir, "preview_road_ramp.jpg"))
        bpy.ops.render.render(write_still=True, scene=scene.name)


def render_feature_previews(collections, out_dir):
    """Each feature assembled on open ground, seen from two sides so every face gets looked at."""
    plain = next(k for k, t in JOB["tiles"].items() if t["corners"] == "FFFF" and not t["doors"] and not t.get("feature"))
    for index, feature in enumerate(JOB["features"]):
        cols, rows = feature["size"]
        tiles = {(t["col"], t["row"]): k for k, t in JOB["tiles"].items() if t.get("featureIndex") == index}
        scene = bpy.data.scenes.new(f"Feature{index}")
        set_world(scene, 0.55)
        add_sun(scene, 1.6)
        for col in range(-1, cols + 1):
            for row in range(-1, rows + 1):
                inst = bpy.data.objects.new(f"feature_{index}_{col}_{row}", None)
                inst.instance_type = "COLLECTION"
                inst.instance_collection = collections[tiles.get((col, row), plain)]
                inst.location = (col * 10.0, row * 10.0, 0.0)
                scene.collection.objects.link(inst)
        tall = max(v[2] for builder in build_feature(index).values() for v in builder.verts)
        target = ((cols - 1) * 5.0, (rows - 1) * 5.0, max(2.0, tall / 2 - 0.5))
        render_settings(scene, 1200, 800, "")
        for label, yaw in (("a", 25), ("b", 205)):
            add_camera(scene, target, max(16 + 11 * max(cols, rows), 8 + 2.6 * tall), 28, yaw)
            scene.render.filepath = os.path.join(out_dir, f"preview_feature{index + 1}{label}.jpg")
            bpy.ops.render.render(write_still=True, scene=scene.name)


def main():
    global QUICK
    args = sys.argv[sys.argv.index("--") + 1:]
    with open(args[0], encoding="utf8") as f:
        JOB.update(json.load(f))
    out_dir = os.path.abspath(args[1])
    render = args[2] in ("render", "fast")
    QUICK = args[2] == "fast"
    models = os.path.join(out_dir, "models")
    os.makedirs(models, exist_ok=True)
    for stale in os.listdir(models):
        os.remove(os.path.join(models, stale))

    LIQUID.update({"abc"[n]: (n, item["liquid"]) for n, item in enumerate(JOB.get("terrains") or []) if item.get("liquid")})
    FLUID.update(f"l{n}" for n, _ in LIQUID.values())

    bpy.ops.wm.read_factory_settings(use_empty=True)

    paths = make_textures(os.path.join(out_dir, "textures"))
    materials = {k: make_material(k, p) for k, p in paths.items()}

    scene = bpy.context.scene
    scene.name = "Tiles"
    collections = {}
    for column, (key, tile) in enumerate(JOB["tiles"].items()):
        collections[key], nodes = build_tile(key, tile, materials, column)
        export_tile(collections[key].name, nodes, models)
    bpy.context.view_layer.update()

    set_world(scene, 0.55)
    add_sun(scene, 1.6)
    add_camera(scene, ((len(JOB["tiles"]) - 1) * 6.0, 0.0, 0.0), 20 * len(JOB["tiles"]), 42, 14, lens=50)
    render_settings(scene, 1800, 640, os.path.join(out_dir, "preview_tiles.jpg"))
    demo = build_demo_scene(collections, out_dir)
    heights = build_height_demo(collections, out_dir) if JOB.get("heights") else None

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, f"{JOB['prefix']}_tiles.blend"))
    if render:
        bpy.ops.render.render(write_still=True, scene=scene.name)
        bpy.ops.render.render(write_still=True, scene=demo.name)
        if heights:
            render_height_previews(heights, collections, out_dir)
        if JOB.get("features"):
            render_feature_previews(collections, out_dir)
        if JOB.get("crossers"):
            render_street_previews(collections, out_dir)
    print("BUILD_OK")


if __name__ == "__main__":
    main()
