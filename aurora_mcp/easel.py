"""Paints what stands in the game as a picture, without any window or browser: somebody from their own file, with all they wear and hold. For pictures that become files of the game, such as
portraits, and wherever no browser is. What the user looks at is drawn by the page itself (previewer/page).

The light is a painter's: a warm lamp from one side, a cool one from the other, and one behind them for the edges. Small models have few corners, so it is worked out at each corner only."""
import math
import re
from typing import NamedTuple

from PIL import Image, ImageChops, ImageFilter

import glb
import stage
from gamemodels import rotated
from moves import back, product

SMALL = 512  # pixels of a side: smaller pictures of the game are enlarged first, or each of their dots would be seen
CLEAR = 107  # of 255: what is less than that isn't there, as on the page


class Lamp(NamedTuple):
    way: tuple     # to where it stands, as the eye sees it: right, up, towards the eye
    color: tuple
    sharp: int = 1  # 2: only where it grazes


AROUND = (0.34, 0.33, 0.37)
LAMPS = (Lamp((-0.55, 0.6, 0.6), (0.92, 0.84, 0.72)), Lamp((0.8, 0.05, 0.6), (0.15, 0.18, 0.26)), Lamp((0.75, 0.5, -0.45), (0.5, 0.56, 0.72), 2))


class Surface(NamedTuple):
    """The triangles of one node, where they stand in the whole"""
    node: str
    spots: list
    normals: list
    laid: list
    faces: list
    paint: list | None  # a color for each corner, or None
    picture: Image.Image  # RGBA
    look: stage.Look | None
    lit: tuple
    alpha: float
    under: tuple  # the nodes it hangs on, the nearest first
    mirror: tuple = ()  # (how much of each dot mirrors, what it mirrors), if it does
    bones: tuple = ()  # of a skin: the bone that moves each corner most
    stood: tuple = ()  # where the joint is that it hangs on


# ---- how they stand ----------------------------------------------------------------------------------
def stands(model, pose=None):
    """{node: (spot, turn, size)} in the whole. pose: {node: {"turn": [(time, x, y, z, w)], "place": ..., "size": ...}} of a movement (stage.moves_of), of which the beginning counts"""
    out = {}
    for node in model.nodes:
        name, (spot, turn), size = node.name.lower(), node.place, stage.number(node, "scale", 1)
        keys = (pose or {}).get(name, {})
        spot, turn = keys["place"][0][1:4] if keys.get("place") else spot, keys["turn"][0][1:5] if keys.get("turn") else turn
        size = keys["size"][0][1] if keys.get("size") else size
        if above := out.get((node.parent or "").lower()):
            where, way, wide = above
            spot, turn, size = tuple(a + b for a, b in zip(where, rotated(tuple(v * wide for v in spot), way))), product(way, turn), size * wide
        out.setdefault(name, (spot, turn, size))
    return out


def bent(node, was, there, usual):
    """[(where each corner of a skin is now, how its normal turns, the bone that moves it most)]: its bones carry it from where they usually are. It may have been made on another body than the one
    that wears it (stage.joined)"""
    usual = {name: place[:2] for name, place in usual.items()}
    stood, theirs = getattr(node, "stood", (usual[node.name.lower()], usual))
    named, first, known, out = getattr(node, "named", {}), next(iter(there.values())), {}, []
    for i in was:
        row = node.tables["weights"][i]
        spot, whole, turns = (0.0, 0.0, 0.0), 0.0, []
        at = tuple(float(v) for v in node.tables["verts"][i][:3])
        for bone, much in zip(row[::2], row[1::2]):
            much, bone = float(much), str(bone).lower()
            if much <= 0:
                continue
            if bone not in known:
                now = there.get(named.get(bone, bone), first)
                then = theirs.get(bone) or usual.get(bone, first[:2])
                turn = product(back(then[1]), stood[1])
                known[bone] = now, rotated(tuple(a - b for a, b in zip(stood[0], then[0])), back(then[1])), turn, product(now[1], turn)
            (where, way, wide), off, turn, full = known[bone]
            seen = tuple(a + b for a, b in zip(rotated(at, turn), off))
            moved = tuple(a + b for a, b in zip(where, rotated(tuple(v * wide for v in seen), way)))
            spot, whole = tuple(a + much * b for a, b in zip(spot, moved)), whole + much
            turns.append((much, full, named.get(bone, bone)))
        if whole:
            out.append((tuple(v / whole for v in spot), *max(turns)[1:]))
        else:
            where, way, wide = there[node.name.lower()]
            out.append((tuple(a + b for a, b in zip(where, rotated(tuple(v * wide for v in at), way))), way, ""))
    return out


def surfaces(model, pictures, mirrors="", pose=None):
    """[Surface] of a model as stage.Pictures and doll.creature give it. mirrors: the picture that shines on it, "" for none"""
    there, above, out = stands(model, pose), {node.name.lower(): (node.parent or "").lower() for node in model.nodes}, []
    usual, images = stands(model) if pose else there, {}

    def image(name):
        if name not in images:
            with Image.open(pictures.folder / name) as file:
                images[name] = file.convert("RGBA")
        return images[name]
    for node in model.nodes:
        if not stage.is_seen(node):
            continue
        spots, normals, laid, faces, was = stage.corners_of(node)
        name = node.name.lower()
        (where, way, wide), bones = there[name], ()
        if node.kind == "skin" and node.tables.get("weights"):
            now = bent(node, was, there, usual)
            spots, normals, bones = [one[0] for one in now], [rotated(normal, one[1]) for normal, one in zip(normals, now)], tuple(one[2] for one in now)
        else:
            spots = [tuple(a + b for a, b in zip(where, rotated(tuple(v * wide for v in p), way))) for p in spots]
            normals = [rotated(normal, way) for normal in normals]
        look = pictures.look(str((node.values.get("bitmap") or [""])[0]), stage.number(node, "transparencyhint", 0) > 0, mirrors, getattr(node, "dyes", None))
        plain = tuple(round(255 * min(1, max(0, v))) for v in node.numbers("diffuse", (1, 1, 1))[:3])
        under, step = [], above.get(name)
        while step and step not in under:
            under.append(step)
            step = above.get(step)
        paint = [tuple(float(v) for v in node.tables["colors"][i][:3]) for i in was] if "colors" in node.tables else None
        out.append(Surface(name, spots, normals, laid, list(zip(faces[::3], faces[1::3], faces[2::3])), paint, image(look.file) if look else Image.new("RGBA", (4, 4), (*plain, 255)), look,
                           tuple(node.numbers("selfillumcolor", (0, 0, 0))[:3]), stage.number(node, "alpha", 1), tuple(under),
                           (image(look.mirror).getchannel("R"), image(look.around).convert("RGB")) if look and look.mirror and look.around else (), bones,
                           there[under[0]][0] if under and under[0] in there else ()))
    return out


def spots_on(some, pattern):
    """The corners that hang on nodes or bones of such a name, such as those of a head: r"head|jaw" """
    known = {}

    def fits(name):
        if name not in known:
            known[name] = bool(re.search(pattern, name))
        return known[name]
    return [spot for one in some for whole in [any(map(fits, (one.node, *one.under)))] for n, spot in enumerate(one.spots) if whole or one.bones and fits(one.bones[n])]


def box(spots, view):
    """(left, right, low, high) of these corners, as that eye sees them"""
    seen = [view(p) for p in spots]
    return min(p[0] for p in seen), max(p[0] for p in seen), min(p[1] for p in seen), max(p[1] for p in seen)


# ---- the brush ----------------------------------------------------------------------------------------
def light(normal, lamps=LAMPS, around=AROUND):
    out = list(around)
    for (x, y, z), color, sharp in lamps:
        much = max(0.0, (normal[0] * x + normal[1] * y + normal[2] * z) / math.sqrt(x * x + y * y + z * z)) ** sharp
        for n in range(3):
            out[n] += much * color[n]
    return out


def painted(some, size, view, frame, lamps=LAMPS, around=AROUND, more=2, deep=0.0):
    """-> an RGBA picture, clear where nothing stands. view: as glb.angle gives it. frame: (left, right, low, high) of the view. more: so many times as large at first. deep: how much darker what
    lies behind something gets, 0 to 1: under a chin, between an arm and the body"""
    width, height = size[0] * more, size[1] * more
    left, right, low, high = frame
    scale = min(width / (right - left), height / (high - low))
    left, high = (left + right) / 2 - width / 2 / scale, (low + high) / 2 + height / 2 / scale
    depth, dots = [-1e9] * (width * height), bytearray(4 * width * height)
    solid = [one for one in some if one.alpha > 0.9 and not (one.look and one.look.kind in ("clear", "add"))]
    clear = [one for one in some if one not in solid and one.alpha > 0.02]
    for one in (*solid, *sorted(clear, key=lambda one: max((view(p)[2] for p in one.spots), default=0))):
        brush(one, view, scale, left, high, width, height, depth, dots, lamps, around, one in clear)
    page = Image.frombytes("RGBA", (width, height), bytes(dots))
    if deep:
        page = shaded(page, depth, 1 / scale, deep)
    return page.resize(size, Image.Resampling.LANCZOS)


def brush(one, view, scale, left, high, width, height, depth, dots, lamps, around, clear):
    picture, look = one.picture, one.look
    if max(picture.size) <= SMALL:
        picture = picture.resize((picture.width * 3, picture.height * 3), Image.Resampling.BICUBIC)
    across, down = picture.size
    pixels = picture.tobytes()
    shines = (one.mirror[0].resize((across, down), Image.Resampling.BICUBIC).tobytes(), one.mirror[1].resize((256, 256), Image.Resampling.BICUBIC).tobytes()) if one.mirror else None
    turned = [glb.unit(view(n)) for n in one.normals]
    lights = [[min(1.35, a + b) for a, b in zip(light(n, lamps, around), one.lit)] for n in turned]
    if one.paint:
        lights = [[a * b for a, b in zip(*pair)] for pair in zip(lights, one.paint)]
    spots = [((x - left) * scale, (high - y) * scale, z) for x, y, z in map(view, one.spots)]
    laid = [(u * across, v * down) for u, v in one.laid]
    alpha, adds = one.alpha, bool(look and look.kind == "add")
    for corners in one.faces:
        (ax, ay, _), (bx, by, _), (cx, cy, _) = (spots[i] for i in corners)
        whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if whole >= -1e-9:  # its back
            continue
        top, bottom = max(0, math.ceil(min(ay, by, cy) - 0.5)), min(height - 1, math.floor(max(ay, by, cy) - 0.5))
        if top > bottom or max(ax, bx, cx) < 0 or min(ax, bx, cx) > width:
            continue
        values = [(spots[i][2], *laid[i], *lights[i], *(turned[i] if shines else ())) for i in corners]
        steps = [((cy - ay) * (b - a) - (by - ay) * (c - a)) / whole for a, b, c in zip(*values)]
        edges = [((x1, y1), (x2, y2)) for (x1, y1), (x2, y2) in (((ax, ay), (bx, by)), ((bx, by), (cx, cy)), ((cx, cy), (ax, ay))) if y1 != y2]
        for y in range(top, bottom + 1):
            py = y + 0.5
            cuts = [x1 + (py - y1) * (x2 - x1) / (y2 - y1) for (x1, y1), (x2, y2) in edges if (y1 <= py) != (y2 <= py)]
            if len(cuts) < 2:
                continue
            first, last = max(0, math.ceil(min(cuts) - 0.5)), min(width - 1, math.floor(max(cuts) - 0.5))
            if first > last:
                continue
            v, w = ((first + 0.5 - ax) * (cy - ay) - (cx - ax) * (py - ay)) / whole, ((bx - ax) * (py - ay) - (first + 0.5 - ax) * (by - ay)) / whole
            start = [a + v * (b - a) + w * (c - a) for a, b, c in zip(*values)]
            line = y * width + first, y * width + last + 1
            if clear:
                blended(line, start, steps, pixels, across, down, depth, dots, alpha, adds)
            elif shines:
                mirrored(line, start, steps, pixels, across, down, depth, dots, shines)
            else:
                z, u, t, r, g, b = start
                dz, du, dt, dr, dg, db = steps
                for at in range(*line):
                    if z > depth[at]:
                        dot = (int(t) % down * across + int(u) % across) * 4
                        if pixels[dot + 3] > CLEAR:
                            depth[at] = z
                            dots[at * 4:at * 4 + 4] = min(255, int(pixels[dot] * r)), min(255, int(pixels[dot + 1] * g)), min(255, int(pixels[dot + 2] * b)), 255
                    z += dz
                    u += du
                    t += dt
                    r += dr
                    g += dg
                    b += db


def mirrored(line, start, steps, pixels, across, down, depth, dots, shines):
    """A line of something that mirrors: the page lays what is around it as the game does, by where its normal looks"""
    much, around = shines
    z, u, t, r, g, b, x, y, near = start
    dz, du, dt, dr, dg, db, dx, dy, dn = steps
    for at in range(*line):
        if z > depth[at]:
            dot = int(t) % down * across + int(u) % across
            if pixels[dot * 4 + 3] > 0:
                share, long = much[dot] / 255, 1 / (math.sqrt(x * x + y * y + near * near) or 1)
                far = 0.5 * long / (1 + abs(near * long))
                ring = (int((0.5 - y * far) * 256) % 256 * 256 + int((0.5 + x * far) * 256) % 256) * 3
                keep = 1 - share
                depth[at], dot = z, dot * 4
                dots[at * 4:at * 4 + 4] = (min(255, int((pixels[dot] * keep + around[ring] * share) * r)), min(255, int((pixels[dot + 1] * keep + around[ring + 1] * share) * g)),
                                           min(255, int((pixels[dot + 2] * keep + around[ring + 2] * share) * b)), 255)
        z += dz
        u += du
        t += dt
        r += dr
        g += dg
        b += db
        x += dx
        y += dy
        near += dn


def blended(line, start, steps, pixels, across, down, depth, dots, alpha, adds):
    """A line of glass, a veil or a glow: what is behind it shines through"""
    values = start
    for at in range(*line):
        z, u, t, r, g, b = values[:6]
        if z > depth[at]:
            dot = (int(t) % down * across + int(u) % across) * 4
            share = alpha * pixels[dot + 3] / 255
            if share > 0.01:
                at *= 4
                there = dots[at:at + 4]
                keep = 1 if adds else 1 - share
                shine = max(pixels[dot:dot + 3]) / 255 * share if adds else share
                dots[at:at + 4] = (*(min(255, int(old * keep + new * lamp * share)) for old, new, lamp in zip(there, pixels[dot:dot + 3], (r, g, b))), min(255, int(there[3] + (255 - there[3]) * shine)))
        values = [a + b for a, b in zip(values, steps)]


def shaded(page, depth, dot, deep, wide=0.05):
    """Darker where something stands before it: the difference between how near each dot is and how near all around it is. dot: meters, wide: meters around"""
    there = [z for z in depth if z > -1e8]
    if not there:
        return page
    near, far = max(there), min(there)
    span = max(near - far, 1e-6)
    shape = Image.frombytes("L", page.size, bytes(int(255 * (z - far) / span) if z > -1e8 else 0 for z in depth))
    room = shape.filter(ImageFilter.GaussianBlur(wide / dot))
    dark = ImageChops.subtract(room, shape).point(lambda v: 255 - min(int(255 * deep), int(v * span / 255 / wide * 255 * deep * 2)))
    red, green, blue, alpha = page.split()
    return Image.merge("RGBA", (*(ImageChops.multiply(band, dark) for band in (red, green, blue)), alpha))
