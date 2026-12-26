"""make_book.py -- the picture of the wiki in README: a giant book with a goblet, scrolls, ink and quill, and coins. Drawn by Blender, all of it modeled here:

    blender -b --factory-startup --python docs/make_book.py -- OUT.png [width of the picture] [samples]

make_buttons.py knows where it goes. The font is the bold Palatino of this computer, or Blender's own."""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT, *more = sys.argv[sys.argv.index("--") + 1:]
WIDE, SAMPLES = (int(v) for v in (*more, *("1600", "256")[len(more):]))
chance = random.Random(20)
scene = bpy.context.scene
for one in list(bpy.data.objects):
    bpy.data.objects.remove(one)


# ---- what things are made of ----------------------------------------------------------------------------------------------
def stuff(name, color, rough=0.5, metal=0.0, **more):
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    main = next(node for node in made.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    for key, value in {"Base Color": (*color, 1), "Roughness": rough, "Metallic": metal, **more}.items():
        main.inputs[key].default_value = value
    return made, made.node_tree, main


def add(tree, kind, **values):
    node = tree.nodes.new(kind)
    for key, value in values.items():
        if key in node.inputs:
            node.inputs[key].default_value = value
        else:
            setattr(node, key, value)
    return node


def bumped(tree, main, height, strength, distance=0.02):
    bump = add(tree, "ShaderNodeBump", Strength=strength, Distance=distance)
    tree.links.new(height, bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], main.inputs["Normal"])


def ramp(tree, value, *stops):
    node = tree.nodes.new("ShaderNodeValToRGB")
    for n, (at, color) in enumerate(stops):
        one = node.color_ramp.elements[n] if n < 2 else node.color_ramp.elements.new(at)
        one.position, one.color = at, (*color, 1)
    tree.links.new(value, node.inputs["Fac"])
    return node.outputs["Color"]


def leather(name, dark, light, worn):
    made, tree, main = stuff(name, dark, 0.45)
    where = add(tree, "ShaderNodeTexCoord").outputs["Object"]
    cloud, grain = add(tree, "ShaderNodeTexNoise", Scale=1.6, Detail=8.0, Roughness=0.65), add(tree, "ShaderNodeTexVoronoi", Scale=22.0, feature="SMOOTH_F1")
    scars = add(tree, "ShaderNodeTexNoise", Scale=7.0, Detail=10.0, Roughness=0.8, Distortion=1.2)
    for one in (cloud, grain, scars):
        tree.links.new(where, one.inputs["Vector"])
    tone = ramp(tree, cloud.outputs[0], (0.32, dark), (0.72, light))
    edge = add(tree, "ShaderNodeNewGeometry").outputs["Pointiness"]
    rubbed = add(tree, "ShaderNodeMapRange", **{"From Min": 0.505, "From Max": 0.60})
    tree.links.new(edge, rubbed.inputs["Value"])
    mixed = add(tree, "ShaderNodeMix", data_type="RGBA")
    tree.links.new(rubbed.outputs["Result"], mixed.inputs["Factor"])
    tree.links.new(tone, mixed.inputs[6])
    mixed.inputs[7].default_value = (*worn, 1)
    tree.links.new(mixed.outputs[2], main.inputs["Base Color"])
    deep = add(tree, "ShaderNodeMath", operation="ADD")
    tree.links.new(grain.outputs[0], deep.inputs[0])
    tree.links.new(scars.outputs[0], deep.inputs[1])
    bumped(tree, main, deep.outputs[0], 0.55, 0.035)
    return made


def metal(name, color, rough=0.2, dents=0.12):
    made, tree, main = stuff(name, color, rough, 1.0)
    where = add(tree, "ShaderNodeTexCoord").outputs["Object"]
    noise = add(tree, "ShaderNodeTexNoise", Scale=5.0, Detail=6.0)
    tree.links.new(where, noise.inputs["Vector"])
    how = add(tree, "ShaderNodeMapRange", **{"To Min": rough * 0.6, "To Max": rough * 1.9})
    tree.links.new(noise.outputs[0], how.inputs["Value"])
    tree.links.new(how.outputs["Result"], main.inputs["Roughness"])
    bumped(tree, main, noise.outputs[0], dents, 0.03)
    return made


def parchment(name, lines=0.0):
    made, tree, main = stuff(name, (0.72, 0.54, 0.31), 0.75)
    where = add(tree, "ShaderNodeTexCoord").outputs["Object"]
    noise = add(tree, "ShaderNodeTexNoise", Scale=2.4, Detail=10.0, Roughness=0.7)
    tree.links.new(where, noise.inputs["Vector"])
    tree.links.new(ramp(tree, noise.outputs[0], (0.30, (0.42, 0.25, 0.11)), (0.62, (0.80, 0.63, 0.39))), main.inputs["Base Color"])
    if lines:  # the leaves of a book
        leaves = add(tree, "ShaderNodeTexWave", Scale=lines, Distortion=0.6, Detail=3.0, bands_direction="Y")
        tree.links.new(where, leaves.inputs["Vector"])
        bumped(tree, main, leaves.outputs[0], 0.8, 0.04)
    else:
        bumped(tree, main, noise.outputs[0], 0.3, 0.03)
    return made


GOLD, SILVER, COPPER = metal("gold", (1.0, 0.70, 0.16)), metal("silver", (0.78, 0.80, 0.84), 0.22), metal("copper", (0.86, 0.36, 0.17), 0.25)
OLD_GOLD = metal("old gold", (0.90, 0.59, 0.14), 0.26, 0.3)
RUBY = stuff("ruby", (0.50, 0.0, 0.008), 0.03, 0.0, **{"IOR": 1.77, "Transmission Weight": 0.55, "Coat Weight": 1.0, "Emission Color": (0.7, 0.0, 0.012, 1), "Emission Strength": 0.10})[0]
HIDE = leather("leather", (0.030, 0.0075, 0.004), (0.115, 0.028, 0.011), (0.30, 0.12, 0.05))
STRAP = leather("strap", (0.035, 0.013, 0.007), (0.09, 0.032, 0.014), (0.26, 0.12, 0.06))
PAPER, LEAVES = parchment("parchment"), parchment("leaves", 14.0)
WAX = stuff("wax", (0.42, 0.008, 0.012), 0.3, 0.0, **{"Subsurface Weight": 0.15, "Coat Weight": 0.4})[0]
RIBBON = stuff("ribbon", (0.35, 0.01, 0.02), 0.5, 0.0, **{"Sheen Weight": 0.6})[0]
GLASS = stuff("glass", (0.62, 0.86, 0.90), 0.04, 0.0, **{"IOR": 1.48, "Transmission Weight": 1.0})[0]
INK = stuff("ink", (0.004, 0.006, 0.03), 0.06, 0.0, **{"Coat Weight": 1.0})[0]
WINE = stuff("wine", (0.16, 0.0, 0.012), 0.05, 0.0, **{"Coat Weight": 1.0})[0]
CORK = stuff("shaft", (0.86, 0.76, 0.55), 0.4)[0]
SCRIPT = stuff("script", (0.09, 0.035, 0.015), 0.8)[0]


# ---- shapes -----------------------------------------------------------------------------------------------------------------
def thing(name, mesh, made, at=(0, 0, 0), turn=(0, 0, 0), inside=None, smooth=True, bevel=0.0, steps=3):
    """turn: degrees. inside: what it belongs to, which moves it"""
    if isinstance(mesh, bmesh.types.BMesh):
        bm, mesh = mesh, bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
    one = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(one)
    one.data.materials.append(made)
    one.location, one.rotation_euler, one.parent = at, [math.radians(v) for v in turn], inside
    if bevel:
        soft = one.modifiers.new("soft", "BEVEL")
        soft.width, soft.segments, soft.limit_method = bevel, steps, "ANGLE"
    if smooth and hasattr(mesh, "polygons"):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        if bevel:
            one.modifiers.new("even", "WEIGHTED_NORMAL")
    return one


def box(size, at=(0, 0, 0), cuts=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(at) @ Matrix.Diagonal((*size, 1)))
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    return bm


def turned(profile, around=96):
    """What a potter makes. profile: [(from the middle, height)] from below to above"""
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in (2 * math.pi * n / around for n in range(around))] for r, z in profile]
    for low, high in zip(rings, rings[1:]):
        for n in range(around):
            bm.faces.new((low[n], low[(n + 1) % around], high[(n + 1) % around], high[n]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def curved(points, many=14):
    """A smooth line through these points of a profile"""
    out, all_ = [], [points[0], *points, points[-1]]
    for a, b, c, d in zip(all_, all_[1:], all_[2:], all_[3:]):
        for n in range(many):
            t = n / many
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return [(max(0.0, r), z) for r, z in (*out, points[-1])]


def tube(name, points, thick, made, inside=None, closed=False, flat=1.0, at=(0, 0, 0), turn=(0, 0, 0)):
    """thick: a number, or one for each point"""
    line = bpy.data.curves.new(name, "CURVE")
    line.dimensions, line.bevel_depth, line.bevel_resolution, line.resolution_u = "3D", 1.0, 5, 8
    way = line.splines.new("NURBS" if not closed else "POLY")
    way.points.add(len(points) - 1)
    for n, (one, spot) in enumerate(zip(way.points, points)):
        one.co, one.radius = (*spot, 1), thick[n] if isinstance(thick, (list, tuple)) else thick
    way.use_cyclic_u = closed
    if not closed:
        way.use_endpoint_u, way.order_u = True, 4
    made_ = bpy.data.objects.new(name, line)
    scene.collection.objects.link(made_)
    line.materials.append(made)
    made_.parent, made_.location, made_.rotation_euler = inside, at, [math.radians(v) for v in turn]
    return made_


def gem(at, size, inside=None, turn=(0, 0, 0), high=0.55, setting=GOLD):
    """A ruby in its setting that looks along z"""
    hold = bpy.data.objects.new("gem", None)
    scene.collection.objects.link(hold)
    hold.location, hold.rotation_euler, hold.parent = at, [math.radians(v) for v in turn], inside
    bm = bmesh.new()
    rings = [(1.0, 0.0), (0.98, 0.30), (0.62, 0.80), (0.0, 0.98)]
    levels = [[bm.verts.new((r * math.cos(2 * math.pi * (n + k / 2) / 10), r * math.sin(2 * math.pi * (n + k / 2) / 10), z * high)) for n in range(10)] for k, (r, z) in enumerate(rings[:-1])]
    top = bm.verts.new((0, 0, rings[-1][1] * high * 0.86))
    for low, up in zip(levels, levels[1:]):
        for n in range(10):
            bm.faces.new((low[n], low[(n + 1) % 10], up[n]))
            bm.faces.new((low[(n + 1) % 10], up[(n + 1) % 10], up[n]))
    for n in range(10):
        bm.faces.new((levels[-1][n], levels[-1][(n + 1) % 10], top))
    bmesh.ops.scale(bm, vec=(size, size, size), verts=bm.verts[:])
    thing("ruby", bm, RUBY, inside=hold, smooth=False)
    ring = [(size * 1.12 * math.cos(a), size * 1.12 * math.sin(a), 0.02) for a in (2 * math.pi * n / 40 for n in range(40))]
    tube("setting", ring, size * 0.17, setting, hold, True)
    return hold


# ---- the book ---------------------------------------------------------------------------------------------------------------
W, D, H = 4.7, 1.55, 6.1  # as it stands: wide, deep, high
book = bpy.data.objects.new("book", None)
scene.collection.objects.link(book)
book.location, book.rotation_euler = (0.1, 0.9, 0), (0, 0, math.radians(-27))
for side in (-1, 1):
    thing("board", box((W, 0.15, H), (0.0, side * (D / 2), H / 2), 0), HIDE, inside=book, bevel=0.055, steps=4)
pages = box((W - 0.22, D - 0.14, H - 0.28), (-0.04, 0, H / 2), 8)
for v in pages.verts:  # the leaves bend inwards at the side where one opens it
    if v.co.x > 1:
        v.co.x -= 0.16 * (1 - (2 * v.co.y / D) ** 2)
thing("leaves", pages, LEAVES, inside=book)
spine = bmesh.new()
rows = [[spine.verts.new((-W / 2 + 0.05 - 0.42 * math.cos(a), (D / 2 + 0.07) * math.sin(a), z)) for a in (math.radians(v) for v in range(-90, 91, 6))] for z in (0.0, H)]
for a, b, c, d in zip(rows[0], rows[0][1:], rows[1][1:], rows[1]):
    spine.faces.new((a, b, c, d))
back = thing("spine", spine, HIDE, inside=book)
back.modifiers.new("thick", "SOLIDIFY").thickness = 0.12
for z in (0.85, 1.95, 3.05, 4.15, 5.25):
    tube("band", [(-W / 2 + 0.05 - 0.44 * math.cos(a), (D / 2 + 0.07) * math.sin(a), z) for a in (math.radians(v) for v in range(-88, 89, 8))], 0.085, HIDE, book)
FRONT = -D / 2 - 0.075


def on_cover(name, bm_or_mesh, made, x, z, bevel=0.0, up=0.0, **more):
    """What lies on the front: its own x and y run along it, z comes out of it"""
    return thing(name, bm_or_mesh, made, (x, FRONT - up, z), (90, 0, 0), book, bevel=bevel, **more)


def plate(points, high):
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in points])
    top = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, vec=(0, 0, high), verts=[v for v in top["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def border(inset, thick, round_=0.35):
    """A line of gold around the cover, with corners that are cut out in a bow"""
    x, low, high = W / 2 - inset, inset, H - inset
    out = []
    for cx, cz, begin in ((x, high, 180), (x, low, 90), (-x, low, 0), (-x, high, 270)):
        bow = [(cx + round_ * math.cos(math.radians(begin + turn)), FRONT, cz + round_ * math.sin(math.radians(begin + turn))) for turn in range(0, 91, 9)]
        out += bow
    tube("line", out, thick, OLD_GOLD, book, True)


border(0.36, 0.030, 0.86)
border(0.47, 0.014, 0.86)
for sx in (-1, 1):  # the corners
    for sz in (0, 1):
        shape = [(0, 0), (0.98, 0), (0.93, 0.13), (0.72, 0.17), (0.62, 0.30), (0.44, 0.33), (0.40, 0.40), (0.33, 0.44), (0.30, 0.62), (0.17, 0.72), (0.13, 0.93), (0, 0.98)]
        fit = [(sx * (W / 2 + 0.035 - x), (H + 0.035 - y) if sz else y - 0.035) for x, y in shape]
        on_cover("corner", plate(fit, 0.07), OLD_GOLD, 0, 0, 0.022)
        gem((sx * (W / 2 - 0.24), FRONT - 0.075, H - 0.24 if sz else 0.24), 0.105, book, (90, 0, 0))
        for x, y in ((0.72, 0.075), (0.075, 0.72)):
            on_cover("rivet", turned(curved([(0.062, 0), (0.055, 0.035), (0.0, 0.055)], 6), 24), GOLD, sx * (W / 2 - x), H - y if sz else y, up=0.06)
CENTER = 2.10  # the medal with a ruby of twenty sides
on_cover("medal", turned(curved([(1.10, 0.0), (1.08, 0.075), (0.98, 0.10), (0.92, 0.05), (0.80, 0.045), (0.74, 0.12), (0.62, 0.13), (0.56, 0.03), (0.0, 0.02)], 10), 128), OLD_GOLD, 0, CENTER)
for n in range(16):  # rays
    a = 2 * math.pi * n / 16
    long, wide = (1.52, 0.115) if n % 4 == 0 else (1.30, 0.085)
    points = [(1.02 * math.cos(a - wide), 1.02 * math.sin(a - wide)), (long * math.cos(a), long * math.sin(a)), (1.02 * math.cos(a + wide), 1.02 * math.sin(a + wide))]
    on_cover("ray", plate(points, 0.055), GOLD, 0, CENTER, 0.012)
for n in range(12):
    a = 2 * math.pi * (n + 0.5) / 12
    on_cover("pearl", turned(curved([(0.045, 0), (0.04, 0.03), (0.0, 0.045)], 5), 20), GOLD, 0.86 * math.cos(a), CENTER + 0.86 * math.sin(a), up=0.045)
twenty = bmesh.new()
bmesh.ops.create_icosphere(twenty, subdivisions=1, radius=0.66)
stone = thing("d20", twenty, RUBY, (0, FRONT - 0.13, CENTER), (0, 0, 0), book, smooth=False, bevel=0.012, steps=2)
look = max((face.normal for face in stone.data.polygons), key=lambda n: -n.y).copy()
stone.rotation_mode = "QUATERNION"
first = look.rotation_difference(Vector((0, -1, 0)))
side = next(face for face in stone.data.polygons if (face.normal - look).length < 1e-4)
corner = first @ (stone.data.vertices[side.vertices[0]].co - side.center)
ahead = Matrix.Rotation(-book.rotation_euler.z, 4, "Z") @ Vector((0, -0.955, 0.297))  # to who looks at it
to_us = Vector((0, -1, 0)).rotation_difference(ahead)
stone.rotation_quaternion = to_us @ Matrix.Rotation(math.atan2(corner.x, corner.z), 4, "Y").inverted().to_quaternion() @ first  # one corner of the face in front looks up
lines = thing("edges", stone.data.copy(), OLD_GOLD, stone.location, (0, 0, 0), book, smooth=False)
lines.data.materials.clear()
lines.data.materials.append(GOLD)
lines.rotation_mode, lines.rotation_quaternion = "QUATERNION", stone.rotation_quaternion
wire = lines.modifiers.new("wire", "WIREFRAME")
wire.thickness, wire.offset = 0.030, 0.6
FACE = side.center.length


def words(text, wide, x, z, high, made):
    letters = bpy.data.curves.new(text, "FONT")
    font = Path("C:/Windows/Fonts/palab.ttf")
    if font.is_file():
        letters.font = bpy.data.fonts.load(str(font))
    letters.body, letters.align_x, letters.extrude, letters.bevel_depth, letters.bevel_resolution, letters.space_character = text, "CENTER", high, 0.022, 3, 1.06
    one = bpy.data.objects.new(text, letters)
    scene.collection.objects.link(one)
    letters.materials.append(made)
    bpy.context.view_layer.update()
    one.scale = [wide / one.dimensions.x] * 3
    one.location, one.rotation_euler, one.parent = (x, FRONT - 0.02, z), (math.radians(90), 0, 0), book
    return one


words("WIKI", 3.10, 0, 3.98, 0.05, GOLD)
twenty = words("20", 0.33, 0, CENTER, 0.03, GOLD)
twenty.rotation_mode, twenty.rotation_quaternion = "QUATERNION", to_us @ Matrix.Rotation(math.radians(90), 4, "X").to_quaternion()
twenty.location = stone.location + ahead * (FACE + 0.004) + to_us @ Vector((0, 0, -0.125))
for z in (3.79, 5.10):  # a line with a little stone below and above the title
    tube("rule", [(x * 1.12, FRONT, z) for x in (-1, -0.5, 0, 0.5, 1)], [0.004, 0.024, 0.03, 0.024, 0.004], GOLD, book)
    gem((0, FRONT - 0.02, z), 0.085, book, (90, 0, 0))
for z in (1.30, 3.52):  # straps with a clasp hold it shut
    for size, at in (((0.62, 0.05, 0.40), (W / 2 - 0.22, FRONT - 0.02, z)), ((0.05, D + 0.16, 0.40), (W / 2 + 0.085, 0, z))):
        thing("strap", box(size, at), STRAP, inside=book, bevel=0.018)
    on_cover("clasp", plate([(-0.30, -0.27), (0.22, -0.27), (0.22, 0.27), (-0.30, 0.27), (-0.46, 0.0)], 0.07), OLD_GOLD, W / 2 - 0.42, z, 0.02, 0.04)
    gem((W / 2 - 0.44, FRONT - 0.12, z), 0.10, book, (90, 0, 0))
mark = [(-0.5, -0.1, 0.25), (-0.5, -0.45, 0.10), (-0.55, -1.05, 0.03), (-0.75, -1.65, 0.02), (-0.6, -2.0, 0.02)]
silk = bmesh.new()
rows = [[silk.verts.new((x + side * 0.10, y, z + 0.004)) for side in (-1, 0, 1)] for x, y, z in mark]
for a, b in zip(rows, rows[1:]):
    for n in (0, 1):
        silk.faces.new((a[n], a[n + 1], b[n + 1], b[n]))
band = thing("bookmark", silk, RIBBON, inside=book)
band.modifiers.new("round", "SUBSURF").render_levels = 3
band.modifiers.new("thick", "SOLIDIFY").thickness = 0.012

# ---- the goblet -------------------------------------------------------------------------------------------------------------
goblet = bpy.data.objects.new("goblet", None)
scene.collection.objects.link(goblet)
goblet.location = (-3.55, -1.35, 0)
cup = [(0.0, 0.0), (0.98, 0.0), (1.02, 0.05), (0.98, 0.12), (0.80, 0.17), (0.74, 0.24), (0.42, 0.36), (0.22, 0.52), (0.16, 0.78), (0.17, 0.92)]
knob = [(0.17, 0.92), (0.34, 1.00), (0.40, 1.12), (0.34, 1.24), (0.17, 1.32)]
bowl = [(0.17, 1.32), (0.16, 1.46), (0.30, 1.60), (0.66, 1.78), (0.92, 2.08), (1.00, 2.42), (1.01, 2.80), (1.05, 3.12), (1.10, 3.20), (1.06, 3.24), (1.00, 3.18), (0.95, 2.80), (0.93, 2.42), (0.84, 2.12), (0.5, 1.86), (0.0, 1.80)]
thing("goblet", turned(curved(cup, 8)[:-1] + curved(knob, 8)[:-1] + curved(bowl, 8), 128), GOLD, inside=goblet)
thing("wine", turned([(0.0, 2.86), (0.955, 2.86)], 64), WINE, inside=goblet)
for z, r, thick in ((2.13, 0.955, 0.030), (2.76, 1.02, 0.030), (3.02, 1.045, 0.018), (0.20, 0.79, 0.026), (1.52, 0.23, 0.03)):
    tube("ring", [(r * math.cos(2 * math.pi * n / 90), r * math.sin(2 * math.pi * n / 90), z) for n in range(90)], thick, OLD_GOLD, goblet, True)
for n in range(8):
    a = 45 * n + 8
    x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
    gem((0.995 * x, 0.995 * y, 2.45), 0.165, goblet, (0, 84, a), 0.6, OLD_GOLD)
    b = math.radians(a + 22.5)
    for z in (2.29, 2.45, 2.61):
        thing("pearl", turned(curved([(0.05, 0), (0.045, 0.03), (0.0, 0.05)], 5), 20), OLD_GOLD, (0.99 * math.cos(b), 0.99 * math.sin(b), z), (0, 86, a + 22.5), goblet)
    if n % 2 == 0:
        gem((0.385 * x, 0.385 * y, 1.12), 0.085, goblet, (0, 90, a), 0.6, OLD_GOLD)
    thing("leaf", turned(curved([(0.07, 0), (0.06, 0.03), (0.0, 0.05)], 5), 20), OLD_GOLD, (0.88 * x, 0.88 * y, 0.135), (0, 16, a), goblet)


# ---- scrolls ----------------------------------------------------------------------------------------------------------------
def scroll(at, turn, long, thick, seal=True):
    hold = bpy.data.objects.new("scroll", None)
    scene.collection.objects.link(hold)
    hold.location, hold.rotation_euler = at, [math.radians(v) for v in turn]
    bm, rounds, steps = bmesh.new(), 5.2, 46
    line = []
    for n in range(int(rounds * steps) + 1):
        a, part = 2 * math.pi * n / steps, n / (rounds * steps)
        r = thick * (0.30 + 0.70 * part) + 0.012 * math.sin(3 * a)
        line.append((r * math.cos(a), r * math.sin(a), part))
    ends = [-long / 2, -long / 2 + 0.05, 0, long / 2 - 0.05, long / 2]
    rows = [[bm.verts.new((x, y, z + (0.05 * math.sin(4.0 * part * rounds) + 0.10 * (1 - part)) * (1 if z > 0 else -1) * (z != 0))) for z in ends] for x, y, part in line]
    for a, b in zip(rows, rows[1:]):
        for n in range(len(ends) - 1):
            bm.faces.new((a[n], a[n + 1], b[n + 1], b[n]))
    paper = thing("paper", bm, PAPER, inside=hold)
    paper.modifiers.new("thick", "SOLIDIFY").thickness = 0.018
    if seal:
        loop = [((thick + 0.02) * math.cos(a), (thick + 0.02) * math.sin(a)) for a in (2 * math.pi * n / 48 for n in range(48))]
        for z in (-0.06, 0.0, 0.06):
            tube("cord", [(x, y, z) for x, y in loop], 0.038, RIBBON, hold, True)
        blob = turned(curved([(0.0, 0.0), (0.27, 0.0), (0.30, 0.04), (0.25, 0.09), (0.19, 0.075), (0.17, 0.05), (0.0, 0.05)], 8), 64)
        for v in blob.verts:
            a = math.atan2(v.co.y, v.co.x)
            v.co.xy *= 1 + 0.07 * math.sin(3 * a + 1) + 0.05 * math.sin(5 * a)
        way = math.radians(seal)
        thing("seal", blob, WAX, ((thick + 0.03) * math.cos(way), (thick + 0.03) * math.sin(way), 0), (0, 90, seal), hold)
        star = plate([((0.115 if n % 2 == 0 else 0.05) * math.cos(math.pi * n / 5), (0.115 if n % 2 == 0 else 0.05) * math.sin(math.pi * n / 5)) for n in range(10)], 0.03)
        thing("star", star, WAX, ((thick + 0.075) * math.cos(way), (thick + 0.075) * math.sin(way), 0), (0, 90, seal), hold, bevel=0.008)
    return hold


scroll((3.75, 1.0, 0.44), (90, 0, 28), 3.6, 0.42, 100)
scroll((4.55, 0.60, 0.40), (90, 0, 22), 3.3, 0.38, 80)
scroll((4.10, 0.72, 1.08), (90, 0, 33), 3.4, 0.38, 70)
scroll((-3.95, 1.25, 1.95), (9, 13, 0), 3.9, 0.40, -115)  # one that leans at the back, behind the goblet
scroll((-4.75, 0.95, 0.40), (90, 0, -38), 3.0, 0.38, 60)


def opened(at, turn, long, wide):
    """A sheet that lies there half unrolled, with lines of writing"""
    hold = bpy.data.objects.new("sheet", None)
    scene.collection.objects.link(hold)
    hold.location, hold.rotation_euler = at, [math.radians(v) for v in turn]
    line = [(x, 0.02 + 0.015 * math.sin(3 * x)) for x in (-long / 2 + long * n / 30 for n in range(31))]
    for side, spot in ((1, long / 2), (-1, -long / 2)):
        roll = []
        for n in range(90):
            a, r = 2 * math.pi * n / 34, 0.24 - 0.06 * n / 34
            roll.append((spot + side * r * math.sin(a), 0.26 - r * math.cos(a)))
        line = line + roll if side == 1 else roll[::-1] + line
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y * wide / 2, z)) for y in (-1, -0.5, 0, 0.5, 1)] for x, z in line]
    for a, b in zip(rows, rows[1:]):
        for n in range(4):
            bm.faces.new((a[n], b[n], b[n + 1], a[n + 1]))
    thing("sheet", bm, PAPER, inside=hold).modifiers.new("thick", "SOLIDIFY").thickness = 0.014
    for row in range(7):
        y, x = wide * (0.33 - 0.105 * row), -long / 2 + 0.35
        while x < long / 2 - (0.4 if row < 6 else 1.3):
            much = chance.uniform(0.10, 0.34)
            points = [(x + much * n / 7, y + chance.uniform(-0.024, 0.024), 0.046 + 0.015 * math.sin(3 * x)) for n in range(8)]
            tube("word", points, 0.009, SCRIPT, hold)
            x += much + 0.08
    return hold


opened((0.62, -2.72, 0), (0, 0, 9), 2.5, 1.75)

# ---- ink and quill ----------------------------------------------------------------------------------------------------------
well = bpy.data.objects.new("well", None)
scene.collection.objects.link(well)
well.location = (3.15, -1.75, 0)
outside = curved([(0.0, 0.0), (0.62, 0.0), (0.70, 0.08), (0.72, 0.40), (0.62, 0.68), (0.34, 0.84), (0.28, 0.94), (0.30, 1.08), (0.36, 1.12), (0.34, 1.17), (0.25, 1.14), (0.22, 0.94), (0.28, 0.80), (0.55, 0.62), (0.64, 0.38), (0.60, 0.10), (0.0, 0.08)], 8)
thing("bottle", turned(outside, 96), GLASS, inside=well)
thing("ink", turned(curved([(0.0, 0.10), (0.585, 0.105), (0.625, 0.38), (0.56, 0.585), (0.0, 0.59)], 8), 96), INK, inside=well)
for z, r, thick in ((0.93, 0.315, 0.036), (0.06, 0.70, 0.03)):
    tube("ring", [(r * math.cos(2 * math.pi * n / 60), r * math.sin(2 * math.pi * n / 60), z) for n in range(60)], thick, OLD_GOLD, well, True)
quill = bpy.data.objects.new("quill", None)
scene.collection.objects.link(quill)
quill.location, quill.rotation_euler = (3.08, -1.78, 0.25), (math.radians(4), math.radians(9), math.radians(8))


def bend(t):
    """The shaft: from its point in the ink up to the tip"""
    return Vector((0.95 * t * t * t, -0.12 * math.sin(2.2 * t), 5.2 * t))


tube("shaft", [bend(n / 12) for n in range(13)], [0.012, 0.045, 0.055, 0.055, 0.05, 0.045, 0.04, 0.034, 0.028, 0.022, 0.016, 0.01, 0.004], CORK, quill)
plume, tree, main = stuff("plume", (0.02, 0.25, 0.28), 0.55, 0.0, **{"Sheen Weight": 0.5})
shade = add(tree, "ShaderNodeAttribute", attribute_name="along")
tree.links.new(ramp(tree, shade.outputs["Fac"], (0.0, (0.42, 0.36, 0.24)), (1.0, (0.055, 0.012, 0.15)), (0.16, (0.012, 0.17, 0.15)), (0.60, (0.004, 0.055, 0.15))), main.inputs["Base Color"])
vane = bmesh.new()
along = vane.verts.layers.float.new("along")
MANY = 210
for side in (-1, 1):
    gap = 0.0
    for n in range(MANY):  # a barb after the other, and here and there they part
        t = 0.24 + 0.755 * n / MANY
        if chance.random() < 0.035:
            gap = chance.uniform(0.02, 0.07)
        gap *= 0.80
        full = math.sin(math.pi * min(1, (t - 0.22) / 0.80) ** 0.62) ** 0.7
        reach = (0.50 if side == 1 else 0.36) * full * (1 - 0.25 * gap)
        base_, up = bend(t), (bend(t + 0.01) - bend(t)).normalized()
        out = Vector((side, 0, 0)) - up * up.x * side
        rows = []
        for k in range(6):
            s = k / 5
            spot = base_ + out * reach * s + up * (0.62 * reach * s ** 1.35 - gap * s) + Vector((0, 0.16 * reach * s * s - 0.02 * math.sin(40 * t) * s, 0))
            wide = 0.0125 * (1 - 0.55 * s ** 3)
            pair = [vane.verts.new(spot + up * wide), vane.verts.new(spot - up * wide)]
            for v in pair:
                v[along] = (t - 0.24) / 0.76
            rows.append(pair)
        for a, b in zip(rows, rows[1:]):
            vane.faces.new((a[0], b[0], b[1], a[1]))
thing("vane", vane, plume, inside=quill)

# ---- coins, which fall by themselves ----------------------------------------------------------------------------------------
faces = []
for made in (GOLD, SILVER, COPPER):
    disk = turned(curved([(0.0, 0.0), (0.285, 0.0), (0.30, 0.012), (0.30, 0.048), (0.285, 0.060), (0.262, 0.058), (0.252, 0.046), (0.0, 0.046)], 3), 56)
    for n in range(28):  # a ring of points, and a crown or a star in the middle
        a = 2 * math.pi * n / 28
        bmesh.ops.create_icosphere(disk, subdivisions=1, radius=0.011, matrix=Matrix.Translation((0.224 * math.cos(a), 0.224 * math.sin(a), 0.047)))
    shape = [(-0.12, -0.08), (0.12, -0.08), (0.145, 0.09), (0.065, 0.02), (0.0, 0.13), (-0.065, 0.02), (-0.145, 0.09)] if made is not SILVER else [((0.15 if n % 2 == 0 else 0.062) * math.sin(math.pi * n / 5), (0.15 if n % 2 == 0 else 0.062) * math.cos(math.pi * n / 5)) for n in range(10)]
    bm = plate(shape, 0.016)
    bmesh.ops.translate(bm, vec=(0, 0, 0.044), verts=bm.verts[:])
    mesh = bpy.data.meshes.new("crown")
    bm.to_mesh(mesh)
    disk.from_mesh(mesh)
    mesh = bpy.data.meshes.new("coin")
    disk.to_mesh(mesh)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(35))
    mesh.materials.append(made)
    faces.append(mesh)
ground = thing("ground", box((60, 60, 0.4), (0, 0, -0.2)), PAPER, smooth=False)
bpy.ops.rigidbody.world_add()
scene.rigidbody_world.point_cache.frame_end = 200
scene.rigidbody_world.substeps_per_frame, scene.rigidbody_world.solver_iterations = 20, 30


def solid(one, kind, shape):
    bpy.context.view_layer.objects.active = one
    bpy.ops.rigidbody.object_add(type=kind)
    one.rigid_body.collision_shape, one.rigid_body.friction, one.rigid_body.restitution = shape, 0.75, 0.05
    one.rigid_body.use_margin, one.rigid_body.collision_margin = True, 0.001


solid(ground, "PASSIVE", "BOX")
walls = []
for size, at, turn in (((W + 0.9, D + 0.4, 3), (0.0, 0.9, 1.5), -27), ((2.0, 2.0, 0.24), (-3.55, -1.35, 0.12), 0), ((1.44, 1.44, 1.2), (3.15, -1.75, 0.6), 0), ((3.1, 1.8, 0.09), (0.62, -2.72, 0.045), 9)):
    one = thing("wall", box(size), PAPER, at, (0, 0, turn), smooth=False)
    solid(one, "PASSIVE", "BOX")
    walls.append(one)
coins = []
for n in range(64):
    heap = n < 42
    x, y = (chance.gauss(-1.72, 0.42), chance.gauss(-2.35, 0.34)) if heap else (chance.uniform(-4.9, 4.6), chance.uniform(-3.7, -2.2))
    one = bpy.data.objects.new("coin", faces[0 if chance.random() < 0.80 else chance.choice((1, 2))])
    scene.collection.objects.link(one)
    one.location = (x, y, 0.3 + 0.13 * n if heap else 0.4 + 0.02 * n)
    one.rotation_euler = [chance.uniform(-0.5, 0.5), chance.uniform(-0.5, 0.5), chance.uniform(0, 6.3)]
    solid(one, "ACTIVE", "CONVEX_HULL")
    coins.append(one)
for frame in range(1, 201):
    scene.frame_set(frame)
for one in walls:
    bpy.data.objects.remove(one)
seen = bpy.context.evaluated_depsgraph_get()
rest = {one: one.evaluated_get(seen).matrix_world.copy() for one in coins}
bpy.ops.rigidbody.world_remove()
for one, spot in rest.items():
    one.matrix_world = spot
for one in coins:  # none lies on the ink or the foot of the goblet, and none got through the ground
    x, y, z = rest[one].translation
    if math.dist((x, y), (3.15, -1.75)) < 1.02 or math.dist((x, y), (-3.55, -1.35)) < 1.12 and z > 0.2 or not 0 <= z < 0.8 or y > 0 and abs(x) < 3.2:
        bpy.data.objects.remove(one)
for n in range(6):  # and a small pile that somebody counted
    one = bpy.data.objects.new("coin", faces[0])
    scene.collection.objects.link(one)
    one.location, one.rotation_euler = (-2.42 + chance.uniform(-0.03, 0.03), -3.45 + chance.uniform(-0.03, 0.03), 0.062 * n), (0, 0, chance.uniform(0, 6))

# ---- light, camera and picture ----------------------------------------------------------------------------------------------
ground.is_shadow_catcher = True


def lamp(at, to, size, power, color):
    light = bpy.data.lights.new("lamp", "AREA")
    light.energy, light.size, light.color = power, size, color
    one = bpy.data.objects.new("lamp", light)
    scene.collection.objects.link(one)
    one.location = at
    one.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


lamp((-7, -9, 9), (0, 0, 2.2), 3.0, 1250, (1.0, 0.84, 0.62))
lamp((8, -7, 5), (1, 0, 2), 5.0, 230, (0.80, 0.88, 1.0))
lamp((7, 7, 8), (0, 0, 3), 3.0, 1300, (0.35, 0.95, 0.85))
lamp((-8, 6, 7), (-1, 0, 3), 3.0, 1100, (0.66, 0.45, 1.0))
lamp((0, -11, 1.4), (0, 0, 1.5), 4.0, 70, (1.0, 0.74, 0.46))
world = bpy.data.worlds.new("sky")
scene.world = world
world.use_nodes = True
tree = world.node_tree
back = next(node for node in tree.nodes if node.type == "BACKGROUND")
where = add(tree, "ShaderNodeTexCoord").outputs["Generated"]
clouds = add(tree, "ShaderNodeTexNoise", Scale=2.2, Detail=3.0)
tree.links.new(where, clouds.inputs["Vector"])
tree.links.new(ramp(tree, clouds.outputs[0], (0.34, (0.012, 0.010, 0.014)), (0.70, (0.95, 0.72, 0.46))), back.inputs["Color"])
back.inputs["Strength"].default_value = 0.55

lens = bpy.data.cameras.new("camera")
lens.lens = 60
eye = bpy.data.objects.new("camera", lens)
scene.collection.objects.link(eye)
eye.location = (0.0, -21.2, 8.9)
eye.rotation_euler = (Vector((0.05, 0, 2.50)) - eye.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = eye
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces, scene.cycles.transmission_bounces = SAMPLES, True, 12, 10
scene.render.film_transparent, scene.cycles.film_transparent_glass = True, False
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = WIDE, round(WIDE * 0.62), 100
scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - High Contrast"
scene.view_settings.exposure = 0.0
scene.render.image_settings.file_format, scene.render.image_settings.color_mode, scene.render.image_settings.color_depth = "PNG", "RGBA", "8"
its = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
    try:
        its.compute_device_type = kind
        its.get_devices()
        if any(device.type == kind for device in its.devices):
            for device in its.devices:
                device.use = device.type == kind
            scene.cycles.device = "GPU"
            break
    except TypeError:
        continue
goal = Path(OUT).resolve()
scene.render.filepath = str(goal.with_suffix(".png"))
bpy.ops.render.render(write_still=True)
import numpy  # noqa: E402  (Blender brings it along)
done = bpy.data.images.load(scene.render.filepath)
wide, high = done.size
dots = numpy.array(done.pixels[:], dtype=numpy.float32).reshape(high, wide, 4)
y, x = numpy.mgrid[0:high, 0:wide].astype(numpy.float32)
far = numpy.hypot((x / wide - 0.5) / 0.53, (y / high - 0.22) / 0.40)  # the shadow fades away before the picture ends, so that it lies on any page
soft = numpy.clip((1.0 - far) / 0.45, 0, 1) * numpy.clip(y / high / 0.07, 0, 1)
shadow = dots[..., :3].max(axis=-1) < 0.05
dots[..., 3] = numpy.where(shadow & (dots[..., 3] < 0.985), dots[..., 3] * soft * soft * (3 - 2 * soft), dots[..., 3])
done.pixels = dots.ravel()
done.update()
done.file_format = "WEBP" if goal.suffix == ".webp" else "PNG"
done.save(filepath=str(goal), quality=90)
print("DONE", scene.cycles.device, OUT)
