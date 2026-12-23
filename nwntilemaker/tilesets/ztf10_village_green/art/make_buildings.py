"""Makes this tileset's two buildings in Blender. An example of what a building needs, to copy from.

    blender.exe -b --factory-startup --python make_buildings.py

In metres, standing on z=0, the front looks to -y. A doorway is a real hole 2m wide, 3m tall and 1.4m deep,
because the game puts its own door there.
"""
import math
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPEAT = 2.5        # metres per texture
DOOR, TALL, DEEP = 1.0, 3.0, 1.4


def grain(size, seed, stretch=(1, 1)):
    """Seamless noise in 0..1."""
    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(size) * stretch[1], np.fft.fftfreq(size) * stretch[0], indexing="ij")
    shape = 1 / np.maximum(np.hypot(fx, fy), 1 / size) ** 1.3
    noise = np.fft.ifft2(np.fft.fft2(rng.normal(size=(size, size))) * shape).real
    return (noise - noise.min()) / (noise.max() - noise.min())


def picture(name, color, seed, rows=0, cols=0, stagger=True, stretch=(1, 1), size=512, contrast=0.55):
    """Rows and columns of stones, boards or tiles, each in its own shade, with dark joints."""
    y, x = np.mgrid[0:size, 0:size] / size
    light = 1 - contrast / 2 + contrast * (grain(size, seed, stretch) - 0.5)
    if rows:
        row = np.floor(y * rows)
        across = x * cols + (0.5 * (row % 2) if stagger else 0)
        col = np.floor(across) % cols
        shade = np.random.default_rng(seed + 1).uniform(0.78, 1.12, (rows, cols))
        light = light * shade[row.astype(int), col.astype(int)]
        edge = np.minimum(np.minimum(y * rows % 1, 1 - y * rows % 1) * cols / rows, np.minimum(across % 1, 1 - across % 1))
        light = light * np.clip(edge / 0.07, 0.35, 1)
    pixels = np.ones((size, size, 4), np.float32)
    pixels[..., :3] = np.clip(np.array(color) * light[..., None], 0, 1)
    image = bpy.data.images.new(name, size, size)
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    return image


def material(name, image=None, glow=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    if image:
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        mat.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    if glow:
        bsdf.inputs["Base Color"].default_value = (*glow, 1)
        bsdf.inputs["Emission Color"].default_value = (*glow, 1)
        bsdf.inputs["Emission Strength"].default_value = 1.0
    return mat


class Building:
    def __init__(self, name):
        self.name, self.verts, self.faces, self.uvs, self.mats = name, [], [], [], []

    def face(self, points, mat, uvs=None):
        """Counterclockwise seen from the front. The texture runs along the face, in metres."""
        start = len(self.verts)
        self.verts += points
        self.faces.append(tuple(range(start, start + len(points))))
        self.mats.append(mat)
        if uvs is None:
            a, b, c = (np.array(p) for p in points[:3])
            n = np.cross(b - a, c - a)
            n /= np.linalg.norm(n)
            along = np.array((1.0, 0.0, 0.0)) if abs(n[2]) > 0.999 else np.cross((0, 0, 1), n) / np.linalg.norm(np.cross((0, 0, 1), n))
            up = np.cross(n, along)
            uvs = [(np.dot(p, along) / REPEAT, np.dot(p, up) / REPEAT) for p in points]
        self.uvs += uvs

    def box(self, x0, y0, z0, x1, y1, z1, mat, skip=""):
        """skip: sides nobody sees, of N E S W T B. Leaving them out saves the game work."""
        p = lambda x, y, z: (x, y, z)
        sides = {"S": [p(x0, y0, z0), p(x1, y0, z0), p(x1, y0, z1), p(x0, y0, z1)], "N": [p(x1, y1, z0), p(x0, y1, z0), p(x0, y1, z1), p(x1, y1, z1)],
                 "E": [p(x1, y0, z0), p(x1, y1, z0), p(x1, y1, z1), p(x1, y0, z1)], "W": [p(x0, y1, z0), p(x0, y0, z0), p(x0, y0, z1), p(x0, y1, z1)],
                 "T": [p(x0, y0, z1), p(x1, y0, z1), p(x1, y1, z1), p(x0, y1, z1)], "B": [p(x0, y1, z0), p(x1, y1, z0), p(x1, y0, z0), p(x0, y0, z0)]}
        for side, points in sides.items():
            if side not in skip:
                self.face(points, mat)

    def doorway(self, y, mat, dark):
        """The niche behind a hole in a front wall at y: sides, ceiling and a dark back."""
        x0, x1, back = -DOOR, DOOR, y + DEEP
        self.face([(x0, y, 0), (x0, back, 0), (x0, back, TALL), (x0, y, TALL)], mat)
        self.face([(x1, back, 0), (x1, y, 0), (x1, y, TALL), (x1, back, TALL)], mat)
        self.face([(x0, back, TALL), (x1, back, TALL), (x1, y, TALL), (x0, y, TALL)], mat)
        self.face([(x0, back, 0), (x1, back, 0), (x1, back, TALL), (x0, back, TALL)], dark)

    def save(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        used = list(dict.fromkeys(self.mats))
        for mat in used:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", [used.index(mat) for mat in self.mats])
        mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", [float(v) for uv in self.uvs for v in uv])
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, f"{self.name}.glb"), export_format="GLB", use_selection=True,
                                  export_image_format="JPEG", export_jpeg_quality=80)


def cottage(m):
    """8 x 6.5 m on the ground, with timber framing and a steep roof. The door is in the middle of the front."""
    b = Building("cottage")
    x, y, eaves, ridge, base = 4.0, 3.25, 3.7, 7.4, 0.7
    for x0, x1 in ((-x, -DOOR), (DOOR, x)):
        b.box(x0 - (0.1 if x0 < -2 else 0), -y - 0.1, 0, x1 + (0.1 if x1 > 2 else 0), -y, base, m["stone"], "NB")
        b.face([(x0, -y, base), (x1, -y, base), (x1, -y, eaves), (x0, -y, eaves)], m["plaster"])
    b.face([(-DOOR, -y, TALL), (DOOR, -y, TALL), (DOOR, -y, eaves), (-DOOR, -y, eaves)], m["plaster"])
    b.doorway(-y, m["beam"], m["dark"])
    b.box(-x - 0.1, y, 0, x + 0.1, y + 0.1, base, m["stone"], "SB")
    b.face([(x, y, base), (-x, y, base), (-x, y, eaves), (x, y, eaves)], m["plaster"])
    for side in (-1, 1):
        ring = [(side * x, -side * y, base), (side * x, side * y, base), (side * x, side * y, eaves), (side * x, 0, ridge), (side * x, -side * y, eaves)]
        b.face(ring, m["plaster"])
        low, high = sorted((side * x, side * (x + 0.1)))
        b.box(low, -y - 0.1, 0, high, y + 0.1, base, m["stone"], "BE" if side < 0 else "BW")

    t, w = 0.09, 0.24       # beams stand out from the wall
    for px in (-x, -DOOR - w, DOOR, x - w):
        b.box(px, -y - t, base if abs(px) > 2 else 0, px + w, -y, eaves, m["beam"], "NB")
    for px in (-x, -w / 2, x - w):
        b.box(px, y, base, px + w, y + t, eaves, m["beam"], "SB")
    b.box(-x, -y - t, TALL, x, -y, TALL + w, m["beam"], "N")
    b.box(-x, y, 2.1, x, y + t, 2.1 + w, m["beam"], "S")
    for side in (-1, 1):
        low, high = sorted((side * x, side * (x + t)))
        hidden = "E" if side < 0 else "W"
        for py in (-y, -w / 2, y - w):
            b.box(low, py, base, high, py + w, eaves if abs(py) > 1 else ridge - 0.3, m["beam"], hidden)
        b.box(low, -y, eaves - w, high, y, eaves, m["beam"], hidden)
        for py in (-1.9, 1.9):      # windows that shine at night
            b.box(low, py - 0.6, 1.3, high, py + 0.6, 2.6, m["beam"], hidden)
            out = side * (x + t + 0.01)
            b.face([(out, py - side * 0.45, 1.45), (out, py + side * 0.45, 1.45), (out, py + side * 0.45, 2.45), (out, py - side * 0.45, 2.45)], m["window"])
    for px in (-2.55, 2.55):
        b.box(px - 0.6, -y - t, 1.3, px + 0.6, -y, 2.6, m["beam"], "N")
        b.face([(px - 0.45, -y - t - 0.01, 1.45), (px + 0.45, -y - t - 0.01, 1.45), (px + 0.45, -y - t - 0.01, 2.45), (px - 0.45, -y - t - 0.01, 2.45)], m["window"])

    slope = (ridge - eaves) / y     # the roof: two thick slabs that hang over
    over, side, thick = y + 0.55, x + 0.5, 0.22
    low = ridge - slope * over
    for s in (-1, 1):
        a, c = (-side, s * over), (side, s * over)
        top = [(a[0], a[1], low + thick), (c[0], c[1], low + thick), (side, 0, ridge + thick), (-side, 0, ridge + thick)]
        under = [(-side, 0, ridge), (side, 0, ridge), (c[0], c[1], low), (a[0], a[1], low)]
        rim = [(a[0], a[1], low), (c[0], c[1], low), (c[0], c[1], low + thick), (a[0], a[1], low + thick)]
        for points, mat in ((top, "shingles"), (under, "beam"), (rim, "beam")):
            b.face(points if s < 0 else points[::-1], m[mat])
        for gx in (-side, side):
            gable = [(gx, 0, ridge), (gx, s * over, low), (gx, s * over, low + thick), (gx, 0, ridge + thick)]
            b.face(gable if (s < 0) == (gx < 0) else gable[::-1], m["beam"])
    b.box(1.9, 0.7, 4.8, 2.9, 1.7, 8.3, m["stone"], "B")
    b.box(1.8, 0.6, 8.3, 3.0, 1.8, 8.5, m["stone"])
    b.save()


def tower(m):
    """A watchtower with eight sides, 3.4 m from its middle to each corner. Its front is flat, for the door."""
    b = Building("watchtower")
    n, r, wall, deck = 8, 3.4, 9.0, 0.55
    corner = lambda i, radius: (radius * math.cos(math.tau * (i - 2.5) / n), radius * math.sin(math.tau * (i - 2.5) / n))
    front = -r * math.cos(math.pi / n)
    for i in range(n):
        (ax, ay), (bx, by) = corner(i, r), corner(i + 1, r)
        if i == 0:      # the front: a wall with a hole
            for x0, x1 in ((ax, -DOOR), (DOOR, bx)):
                b.face([(x0, ay, 0), (x1, ay, 0), (x1, ay, TALL), (x0, ay, TALL)], m["stone"])
            b.face([(ax, ay, TALL), (bx, by, TALL), (bx, by, wall), (ax, ay, wall)], m["stone"])
            b.doorway(front, m["stone"], m["dark"])
        else:
            b.face([(ax, ay, 0), (bx, by, 0), (bx, by, wall), (ax, ay, wall)], m["stone"])
        (cx, cy), (dx, dy) = corner(i, r + deck), corner(i + 1, r + deck)       # the wider top, on a slope
        b.face([(ax, ay, wall), (bx, by, wall), (dx, dy, wall + 0.8), (cx, cy, wall + 0.8)], m["stone"])
        b.face([(cx, cy, wall + 0.8), (dx, dy, wall + 0.8), (dx, dy, wall + 1.5), (cx, cy, wall + 1.5)], m["stone"])
        (ex, ey), (fx, fy) = corner(i, r + deck - 0.4), corner(i + 1, r + deck - 0.4)
        b.face([(fx, fy, wall + 0.9), (ex, ey, wall + 0.9), (ex, ey, wall + 1.5), (fx, fy, wall + 1.5)], m["stone"])
        b.face([(cx, cy, wall + 1.5), (dx, dy, wall + 1.5), (fx, fy, wall + 1.5), (ex, ey, wall + 1.5)], m["stone"])
        mix = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        for t0, t1 in ((0.0, 0.3), (0.7, 1.0)):     # battlements
            o0, o1 = mix((cx, cy), (dx, dy), t0), mix((cx, cy), (dx, dy), t1)
            i0, i1 = mix((ex, ey), (fx, fy), t0), mix((ex, ey), (fx, fy), t1)
            z0, z1 = wall + 1.5, wall + 2.2
            for p, q in ((o0, o1), (o1, i1), (i1, i0), (i0, o0)):
                b.face([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], m["stone"])
            b.face([(*o0, z1), (*o1, z1), (*i1, z1), (*i0, z1)], m["stone"])
        if i % 2 == 0 and i:                        # slits of light
            (mx, my), length = mix((ax, ay), (bx, by), 0.5), math.dist((ax, ay), (bx, by))
            ux, uy = (bx - ax) / length, (by - ay) / length
            ox, oy = mx + uy * 0.02, my - ux * 0.02
            for z in (3.2, 6.4):
                b.face([(ox - ux * 0.16, oy - uy * 0.16, z), (ox + ux * 0.16, oy + uy * 0.16, z), (ox + ux * 0.16, oy + uy * 0.16, z + 1.3), (ox - ux * 0.16, oy - uy * 0.16, z + 1.3)], m["window"])
    b.face([(*corner(i, r + deck - 0.4), wall + 0.9) for i in range(n)], m["boards"])
    b.save()


bpy.ops.wm.read_factory_settings(use_empty=True)
MATERIALS = {
    "stone": material("stone", picture("stone", (0.62, 0.59, 0.54), 5, 6, 4)),
    "plaster": material("plaster", picture("plaster", (0.98, 0.92, 0.77), 7, contrast=0.35)),
    "beam": material("beam", picture("beam", (0.40, 0.27, 0.16), 9, stretch=(9, 1))),
    "shingles": material("shingles", picture("shingles", (0.62, 0.31, 0.20), 11, 8, 8)),
    "boards": material("boards", picture("boards", (0.55, 0.41, 0.27), 13, 1, 6, stagger=False, stretch=(7, 1))),
    "dark": material("dark", picture("dark", (0.10, 0.08, 0.07), 15, size=64)),
    "window": material("window", glow=(1.0, 0.68, 0.28)),
}
cottage(MATERIALS)
tower(MATERIALS)
