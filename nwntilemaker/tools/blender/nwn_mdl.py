"""Write a tile as a NWN ASCII model (.mdl) and walkmesh (.wok).

Plain Python: it needs neither an add-on nor a certain version of Blender. The layout and the fixed
values follow the files of the first tileset that was proven in Aurora (see tools/regress.js).
"""
import math

EPS = 1e-9


def _triangles(face):
    """A quad is cut from its second to its fourth corner, anything else is fanned. Faces are convex."""
    if len(face) == 4:
        return [(face[1], face[3], face[0]), (face[1], face[2], face[3])]
    return [(face[0], face[i], face[i + 1]) for i in range(1, len(face) - 1)]


def _vector(values, digits=5):
    return " ".join(f"{value + 0.0:9.{digits}f}" for value in values)


def _node(kind, name, parent, location=(0.0, 0.0, 0.0), facing=0.0):
    """facing: degrees counterclockwise around z."""
    facing = (facing + 180) % 360 - 180
    turn = (0.0, 0.0, 1.0, math.radians(facing)) if facing else (0.0, 1.0, 0.0, 0.0)
    return [f"node {kind} {name}", f"  parent {parent}", f"  position {_vector(location)}", f"  orientation {_vector(turn)}"]


def dummy(name, parent, location, facing=0.0):
    return [*_node("dummy", name, parent, location, facing), "endnode"]


def light(name, parent, location, radius, color):
    return [*_node("light", name, parent, location), "  ambientonly 0", "  ndynamictype 0", "  affectdynamic 1", "  shadow 0",
            "  lightpriority 5", "  fadingLight 1", f"  radius {radius:.1f}", "  multiplier 1.0",
            "  color " + " ".join(f"{c:.2f}" for c in color), "endnode"]


def mesh(name, parent, bitmap, verts, faces, uvs, fade=False, glow=False, smooth=None, seen_through=False, turns=False):
    """faces index verts, and uvs has one entry per vert. smooth: per face, whether it is shaded round. seen_through: its picture
    has holes, and it lies over something else, as a road of the game lies over the grass.
    turns: its picture stays as it is where the tile is turned, as that of the game's water does"""
    if smooth and any(smooth):  # round shading needs corners that are shared
        spot, whole = {}, {}
        for number, face in enumerate(faces):
            for i in face:
                key = (tuple(round(c, 4) for c in verts[i]), 0 if smooth[number] else i + 1)
                whole[i] = spot.setdefault(key, len(spot))
        shared = [None] * len(spot)
        for i, target in whole.items():
            shared[target] = verts[i]
    else:
        whole, shared = range(len(verts)), verts
    triangles, groups = [], []
    for number, face in enumerate(faces):
        for triangle in _triangles(face):
            a, b, c = (verts[i] for i in triangle)
            u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
            area = math.dist((0, 0, 0), (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]))
            if area > EPS:      # a face without an area has no direction, and the game would shade it black
                triangles.append(triangle)
                groups.append(1 if smooth and smooth[number] else 0)
    if not triangles:
        return []
    seen = {}                   # corners at the same place on the texture share a line
    place = [seen.setdefault((round(u, 4) + 0.0, round(v, 4) + 0.0), len(seen)) for u, v in uvs]
    points = list(seen)
    return [
        *_node("trimesh", name, parent), "  wirecolor 1.00 1.00 1.00", f"  bitmap {bitmap}", "  shininess 26",
        "  ambient 1.00 1.00 1.00", "  diffuse 1.00 1.00 1.00", "  specular 0.05 0.05 0.05",
        "  selfillumcolor " + ("1.00 1.00 1.00" if glow else "0.00 0.00 0.00"),
        "  render 1", *(["  transparencyhint 1"] if seen_through else []), f"  shadow {0 if glow or seen_through else 1}", f"  tilefade {1 if fade else 0}", f"  rotatetexture {1 if turns else 0}",
        f"  verts {len(shared)}", *(f"    {_vector(v)}" for v in shared),
        f"  tverts {len(points)}", *(f"    {_vector(p, 4)}  0" for p in points),
        f"  faces {len(triangles)}",
        *(f"    {whole[a]} {whole[b]} {whole[c]} {group}  {place[a]} {place[b]} {place[c]} 0" for (a, b, c), group in zip(triangles, groups)),
        "endnode"]


def aabb_tree(verts, triangles):
    """Rows of (low corner, high corner, triangle or -1), each box before the two it is split into.

    The game finds the ground under a point by walking down this tree, so every triangle has to be in exactly one leaf."""
    rows = []
    boxes = [([min(verts[i][k] for i in t) for k in range(3)], [max(verts[i][k] for i in t) for k in range(3)]) for t in triangles]

    def build(members):
        low = [min(boxes[m][0][k] for m in members) for k in range(3)]
        high = [max(boxes[m][1][k] for m in members) for k in range(3)]
        rows.append((low, high, members[0] if len(members) == 1 else -1))
        if len(members) == 1:
            return
        middle = lambda m, axis: boxes[m][0][axis] + boxes[m][1][axis]
        spread = [max(middle(m, k) for m in members) - min(middle(m, k) for m in members) for k in range(3)]
        axis = spread.index(max(spread))
        members = sorted(members, key=lambda m: (middle(m, axis), m))
        half = len(members) // 2
        build(members[:half])
        build(members[half:])

    build(list(range(len(triangles))))
    return rows


def walkmesh(name, parent, verts, triangles, surfaces):
    """triangles go counterclockwise seen from above. surfaces: a row of surfacemat.2da for each."""
    rows = [f"{_vector(low)}  {_vector(high)}  {triangle:2d}" for low, high, triangle in aabb_tree(verts, triangles)]
    return [*_node("aabb", name, parent), f"  verts {len(verts)}", *(f"    {_vector(v)}" for v in verts),
            f"  faces {len(triangles)}", *(f"    {a} {b} {c} 0  0 0 0 {s}" for (a, b, c), s in zip(triangles, surfaces)),
            f"  aabb {rows[0]}", *(f"       {row}" for row in rows[1:]), "endnode"]


def model(name, nodes):
    """nodes: lists of lines, as the functions above return them."""
    return _text(["# Made by nwntilemaker", "filedependancy unknown", f"newmodel {name}", f"setsupermodel {name} null", "classification TILE",
                  "setanimationscale 1.0", f"beginmodelgeom {name}", f"node dummy {name}", "  parent null", "endnode",
                  *(line for node in sorted(filter(None, nodes), key=lambda n: n[0].split()[2].lower()) for line in node),
                  f"endmodelgeom {name}", f"donemodel {name}"])


def wok(name, node):
    return _text([f"beginwalkmeshgeom {name}", *node, f"endwalkmeshgeom {name}"])


def _text(lines):
    return ("\r\n".join(lines) + "\r\n").encode("ascii")
