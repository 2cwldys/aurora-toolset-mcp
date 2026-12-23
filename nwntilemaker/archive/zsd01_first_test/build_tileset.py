"""Build the zsd01 stone dungeon tileset in Blender and export it with NeverBlender.

Run headless:
    blender.exe -b --factory-startup --python build_tileset.py -- <output_dir>

Produces textures/, models/ (ascii .mdl + .wok), zsd01_tiles.blend and preview renders.
Every tile comes from one 3x3 cell grid, so neighbouring tiles line up in any rotation.
"""
import math
import os
import struct
import sys

import bpy
import numpy as np

PREFIX = "zsd01"
HALF = 5.0                      # tiles are 10x10m, centred on the origin
CUTS = (-5.0, -2.5, 2.5, 5.0)   # wall/floor lines; matches the stock dungeon layout
WALL_H = 5.0                    # visible wall; stock torches sit at about 3.1m
WALK_TOP = 3.0                  # stock walkmesh top, lower than the visible wall
SPLIT_Z = 2.0                   # geometry above this fades when the camera is behind it
PLINTH_H, PLINTH_D = 0.4, 0.12
CORNICE_H, CORNICE_D = 0.25, 0.10
PILLAR_R = 0.30
PILASTER_W, PILASTER_D = 0.35, 0.22
TEX_REPEAT = 5.0                # metres per texture repeat

# name -> corners clockwise from top left (TL, TR, BR, BL)
TILES = {
    "a01": "WWWF",
    "a02": "FWWF",
    "a03": "FWFW",
    "a04": "WFFF",
    "a05": "FFFF",
    "a06": "WWWW",
}

# Sample painted map used for the demo render: one letter per tile corner.
DEMO_MAP = [
    "WWWWWWWW",
    "WFFFWWWW",
    "WFFFWFFW",
    "WFFFFFFW",
    "WWWWFWFW",
    "WWFFWFFW",
    "WWWWWWWW",
]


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


def stone_texture(n, rows, cols, stagger, tint, mortar, joint, seed):
    ids, edge = block_layout(n, rows, cols, stagger, n / 40, seed)
    rng = np.random.default_rng(seed + 2)
    per_block = rng.uniform(0.84, 1.04, rows * cols)[ids]
    grain = fractal_noise(n, 1.1, seed + 3)
    blotch = fractal_noise(n, 1.9, seed + 4)
    pits = np.clip((fractal_noise(n, 0.7, seed + 5) - 0.62) * 6, 0, 1)
    bevel = np.clip((edge - joint) / (joint * 2.2), 0, 1)
    height = bevel ** 0.6 + grain * 0.22 - pits * 0.2
    value = per_block * (0.68 + grain * 0.3 + blotch * 0.26) * (1 - pits * 0.32)
    value = value * shade(height, 2.2)
    rgb = value[..., None] * np.array(tint)
    joint_mask = np.clip((edge - joint * 0.5) / (joint * 0.7), 0, 1)[..., None]
    rgb = rgb * joint_mask + np.array(mortar) * (0.7 + grain[..., None] * 0.5) * (1 - joint_mask)
    return np.clip(rgb, 0, 1)


def write_tga(path, rgb):
    """Uncompressed 24-bit TGA, bottom-left origin like the stock game files."""
    data = (rgb[::-1, :, ::-1] * 255 + 0.5).astype(np.uint8)
    h, w = data.shape[:2]
    with open(path, "wb") as f:
        f.write(struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 24, 0))
        f.write(data.tobytes())


def make_textures(folder):
    os.makedirs(folder, exist_ok=True)
    warm, cool = (0.50, 0.46, 0.41), (0.47, 0.46, 0.46)
    images = {
        # 1.25m slabs: a square grid looks identical after a 90 degree tile rotation
        "floor": stone_texture(1024, 4, 4, 0, warm, (0.13, 0.12, 0.10), 4, 11),
        # staggered joints stay mirror symmetric about the tile edge
        "wall": stone_texture(1024, 8, 4, 1, cool, (0.11, 0.11, 0.12), 4, 23),
        "trim": stone_texture(512, 2, 2, 0, (0.66, 0.63, 0.58), (0.14, 0.13, 0.12), 5, 37),
        "cap": stone_texture(256, 2, 2, 0, (0.05, 0.05, 0.055), (0.02, 0.02, 0.025), 3, 41),
    }
    paths = {}
    for key, rgb in images.items():
        paths[key] = os.path.join(folder, f"{PREFIX}_{key}.tga")
        write_tga(paths[key], rgb)
    return paths


def make_material(key, path):
    mat = bpy.data.materials.new(f"{PREFIX}_{key}")
    mat.use_nodes = True
    mat.use_backface_culling = True
    mat.nvb.mtr.use = False   # plain bitmap; an mtr would demand normal and spec maps
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.85
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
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


def wall_runs(corners):
    """Wall/floor boundaries inside a tile as (start, end, normal towards the floor)."""
    runs = []
    for col in range(3):
        for row in range(3):
            if not cell_is_wall(corners, col, row):
                continue
            x0, x1, y0, y1 = CUTS[col], CUTS[col + 1], CUTS[row], CUTS[row + 1]
            sides = (
                ((col + 1, row), (x1, y0), (x1, y1), (1, 0)),
                ((col - 1, row), (x0, y1), (x0, y0), (-1, 0)),
                ((col, row + 1), (x1, y1), (x0, y1), (0, 1)),
                ((col, row - 1), (x0, y0), (x1, y0), (0, -1)),
            )
            for (nc, nr), a, b, n in sides:
                if 0 <= nc < 3 and 0 <= nr < 3 and not cell_is_wall(corners, nc, nr):
                    runs.append((a, b, n))
    return runs


def turn_points(runs):
    """Points where the wall line changes direction; these get a corner pillar."""
    seen = {}
    for a, b, n in runs:
        for p in (a, b):
            seen.setdefault(p, set()).add(n)
    return [p for p, normals in seen.items()
            if len({abs(n[0]) for n in normals}) > 1]


class MeshBuilder:
    """Collects quads with their own vertices, so every face stays flat shaded."""

    def __init__(self):
        self.verts, self.faces, self.uvs = [], [], []

    def quad(self, pts, uvs):
        base = len(self.verts)
        self.verts.extend(pts)
        self.faces.append(tuple(range(base, base + 4)))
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


def build_geometry(corners):
    """Return {part: MeshBuilder}. Parts ending in _hi fade with the camera."""
    parts = {k: MeshBuilder() for k in ("floor", "wall_lo", "wall_hi", "trim_lo", "trim_hi", "cap")}
    for col in range(3):
        for row in range(3):
            wall = cell_is_wall(corners, col, row)
            parts["cap" if wall else "floor"].flat(
                CUTS[col], CUTS[row], CUTS[col + 1], CUTS[row + 1], WALL_H if wall else 0.0)

    runs = wall_runs(corners)
    for a, b, n in runs:
        # upright() faces right of a->b, so order the ends to face the floor
        a, b = (a, b) if (b[0] - a[0]) * n[1] - (b[1] - a[1]) * n[0] < 0 else (b, a)
        plinth = (n[0] * PLINTH_D, n[1] * PLINTH_D)
        cornice = (n[0] * CORNICE_D, n[1] * CORNICE_D)
        parts["trim_lo"].upright(a, b, 0.0, PLINTH_H, plinth)
        parts["trim_lo"].ledge(a, b, n, PLINTH_D, PLINTH_H)
        parts["wall_lo"].upright(a, b, PLINTH_H, SPLIT_Z)
        parts["wall_hi"].upright(a, b, SPLIT_Z, WALL_H - CORNICE_H)
        parts["trim_hi"].upright(a, b, WALL_H - CORNICE_H, WALL_H, cornice)
        parts["trim_hi"].ledge(a, b, n, CORNICE_D, WALL_H)

    def column(x0, y0, x1, y1, top):
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            parts["trim_lo"].upright(a, b, 0.0, SPLIT_Z)
            parts["trim_hi"].upright(a, b, SPLIT_Z, top)
        parts["trim_hi"].flat(x0, y0, x1, y1, top)

    r = PILLAR_R
    for x, y in turn_points(runs):
        column(x - r, y - r, x + r, y + r, WALL_H + 0.15)

    # long runs get a pilaster so walls don't read as one flat sheet
    w, d = PILASTER_W, PILASTER_D
    for a, b, n in runs:
        if math.dist(a, b) > 3.0:
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            tx, ty = abs(n[1]) * w, abs(n[0]) * w
            xs = (mx - tx, mx + tx, mx + n[0] * d)
            ys = (my - ty, my + ty, my + n[1] * d)
            column(min(xs), min(ys), max(xs), max(ys), WALL_H)
    return parts


def build_walkmesh(corners):
    """Return vertices, triangles and a surface index per triangle.

    It covers the full tile with no T-junctions. Triangles are made here, not by the
    exporter, because the AABB tree and the face list must use the same triangles."""
    index, verts, tris, mats = {}, [], [], []
    stone, nonwalk = 4, 7

    def vid(p):
        if p not in index:
            index[p] = len(verts)
            verts.append(p)
        return index[p]

    def quad(p0, p1, p2, p3, mat):
        a, b, c, d = vid(p0), vid(p1), vid(p2), vid(p3)
        tris.extend([(a, b, c), (a, c, d)])
        mats.extend([mat, mat])

    for col in range(3):
        for row in range(3):
            wall = cell_is_wall(corners, col, row)
            z = WALK_TOP if wall else 0.0
            x0, x1, y0, y1 = CUTS[col], CUTS[col + 1], CUTS[row], CUTS[row + 1]
            quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), nonwalk if wall else stone)
    for a, b, n in wall_runs(corners):
        a, b = (a, b) if (b[0] - a[0]) * n[1] - (b[1] - a[1]) * n[0] < 0 else (b, a)
        quad((*a, 0.0), (*b, 0.0), (*b, WALK_TOP), (*a, WALK_TOP), nonwalk)
    return verts, tris, mats


# --------------------------------------------------------------------------- blender objects

def add_mesh(name, builder, material, parent, collection, fade):
    from neverblender import nvb_def
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(builder.verts, [], builder.faces)
    uv = mesh.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", [c for pair in builder.uvs for c in pair])
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    collection.objects.link(obj)
    nvb = obj.nvb
    nvb.render = True
    nvb.shadow = True
    nvb.ambient = (1.0, 1.0, 1.0)
    nvb.diffuse = (1.0, 1.0, 1.0)
    nvb.specular = (0.05, 0.05, 0.05)
    nvb.shininess = 26
    nvb.smoothgroup = "SEPR"
    nvb.tilefade = nvb_def.Tilefade.FADE if fade else nvb_def.Tilefade.NONE
    return obj


def add_light(name, z, radius, color, parent, collection):
    lamp = bpy.data.lights.new(name, "POINT")
    lamp.color = color
    lamp.energy = 1.0
    lamp.shadow_soft_size = radius
    lamp.use_custom_distance = False
    lamp.nvb.ambientonly = False
    lamp.nvb.isdynamic = False
    lamp.nvb.affectdynamic = True
    lamp.nvb.shadow = False
    lamp.nvb.lightpriority = 5
    lamp.nvb.fadinglight = True
    lamp.nvb.uselensflares = False
    obj = bpy.data.objects.new(name, lamp)
    obj.location = (0.0, 0.0, z)
    obj.parent = parent
    obj.hide_render = True
    collection.objects.link(obj)


def add_dummy(name, location, parent, collection):
    obj = bpy.data.objects.new(name, None)
    obj.location = location
    obj.parent = parent
    collection.objects.link(obj)


def add_walkmesh(name, corners, parent, collection):
    from neverblender import nvb_def, nvb_utils
    verts, tris, mats = build_walkmesh(corners)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], tris)
    nvb_utils.create_wok_materials(mesh)
    mesh.polygons.foreach_set("material_index", mats)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    obj.nvb.meshtype = nvb_def.Meshtype.AABB
    obj.nvb.render = False
    obj.hide_render = True
    obj.hide_set(False)
    collection.objects.link(obj)
    obj.display_type = "WIRE"


def source_light_spots(corners):
    """Flame positions for the area's source light setting, kept close to a wall."""
    runs = wall_runs(corners)
    spots = []
    for a, b, n in runs[:2]:
        spots.append(((a[0] + b[0]) / 2 + n[0] * 0.4, (a[1] + b[1]) / 2 + n[1] * 0.4, 3.1))
    while len(spots) < 2:
        spots.append((0.0, 0.0, 3.1))
    return spots


def build_tile(key, corners, materials, column):
    from neverblender import nvb_def
    name = f"{PREFIX}_{key}_01"
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    root = bpy.data.objects.new(name, None)
    root.nvb.classification = nvb_def.Classification.TILE
    root.location = (column * 12.0, 0.0, 0.0)   # root position is not exported
    collection.objects.link(root)
    collection.instance_offset = root.location

    add_light(f"{name}ml1", 5.0, 14.0, (0.0, 0.0, 0.0), root, collection)
    add_light(f"{name}ml2", 4.0, 5.0, (0.0039, 0.0039, 0.0039), root, collection)
    spot1, spot2 = source_light_spots(corners)
    add_dummy(f"{name}sl1", spot1, root, collection)
    add_dummy(f"{name}sl2", spot2, root, collection)

    material_for = {"floor": "floor", "wall_lo": "wall", "wall_hi": "wall",
                    "trim_lo": "trim", "trim_hi": "trim", "cap": "cap"}
    for part, builder in build_geometry(corners).items():
        if builder.faces:
            add_mesh(f"{name}_{part}", builder, materials[material_for[part]], root, collection,
                     part.endswith("_hi") or part == "cap")
    add_walkmesh(f"{name}_wg", corners, root, collection)
    return root, collection


def export_tile(root, folder):
    bpy.context.view_layer.objects.active = root
    bpy.ops.scene.nvb_mdlexport(
        filepath=os.path.join(folder, root.name + ".mdl"),
        export_animations=False, export_walkmesh=True, export_normals=False,
        export_smoothing_mode="GROUP", uv_mode="REN", uv_order="ACT",
        apply_modifiers=False, strip_trailing=False, batch_mode="OFF")


# --------------------------------------------------------------------------- previews

def find_tile(target):
    """Pick a tile and its counter-clockwise quarter turns for a corner pattern."""
    for key, corners in TILES.items():
        for turns in range(4):
            if all(target[i] == corners[(i + turns) % 4] for i in range(4)):
                return key, turns
    raise ValueError(f"no tile for corners {target}")


def render_settings(scene, width, height, path):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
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
    scene = bpy.data.scenes.new("Demo")
    set_world(scene, 0.42)
    add_sun(scene, 0.35)
    rows, cols = len(DEMO_MAP) - 1, len(DEMO_MAP[0]) - 1
    used = set()
    for r in range(rows):
        for c in range(cols):
            target = (DEMO_MAP[r][c], DEMO_MAP[r][c + 1], DEMO_MAP[r + 1][c + 1], DEMO_MAP[r + 1][c])
            key, turns = find_tile(target)
            used.add(key)
            inst = bpy.data.objects.new(f"demo_{r}_{c}", None)
            inst.instance_type = "COLLECTION"
            inst.instance_collection = collections[key]
            inst.location = (c * 10.0, -r * 10.0, 0.0)
            inst.rotation_euler = (0.0, 0.0, turns * math.pi / 2)
            scene.collection.objects.link(inst)
            if "F" in target:
                glow = bpy.data.objects.new(f"torch_{r}_{c}", bpy.data.lights.new(f"torch_{r}_{c}", "POINT"))
                glow.data.energy = 170
                glow.data.color = (1.0, 0.62, 0.3)
                glow.data.shadow_soft_size = 0.5
                glow.location = (c * 10.0, -r * 10.0, 3.6)
                scene.collection.objects.link(glow)
    print("demo map uses tiles:", sorted(used))
    add_camera(scene, ((cols - 1) * 5.0, -(rows - 1) * 5.0 - 4.0, 0.0), 125, 58, 12)
    render_settings(scene, 1600, 1000, os.path.join(out_dir, "preview_demo_layout.png"))
    return scene


def main():
    out_dir = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
    models = os.path.join(out_dir, "models")
    os.makedirs(models, exist_ok=True)
    for stale in os.listdir(models):
        os.remove(os.path.join(models, stale))
    bpy.ops.preferences.addon_enable(module="neverblender")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="neverblender")

    paths = make_textures(os.path.join(out_dir, "textures"))
    materials = {k: make_material(k, p) for k, p in paths.items()}

    scene = bpy.context.scene
    scene.name = "Tiles"
    roots, collections = {}, {}
    for column, (key, corners) in enumerate(TILES.items()):
        roots[key], collections[key] = build_tile(key, corners, materials, column)
    bpy.context.view_layer.update()
    for root in roots.values():
        export_tile(root, models)

    set_world(scene, 0.55)
    add_sun(scene, 1.6)
    add_camera(scene, (30.0, 0.0, 0.0), 118, 42, 14, lens=50)
    render_settings(scene, 1800, 640, os.path.join(out_dir, "preview_tiles.png"))

    demo = build_demo_scene(collections, out_dir)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, f"{PREFIX}_tiles.blend"))
    bpy.ops.render.render(write_still=True, scene=scene.name)
    bpy.ops.render.render(write_still=True, scene=demo.name)
    print("BUILD_OK")


main()
