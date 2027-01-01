"""A house after a picture of its front: what is painted there is its front, and what nobody painted follows from it. Where the walls end and the roof begins is read from the outline and the colors, the
door gives the measure (the game hangs its own one, 2 x 3 m, into a real hole), and the sides and the back are made of pieces of the same walls.
Rows and columns are dots of the small mask of carved.cut_out: row 0 is the top. Meters stand on z = 0, with the front to -y, as in the tile maker"""
import math
import re
from typing import NamedTuple

import carved
import glb
from PIL import Image, ImageFilter, ImageStat

DOOR, TALL, DEEP = 1.0, 3.0, 1.4  # half as wide, as high and as deep as the hole for a door of the game
ROUND = re.compile(r"\b(?:round|circular|(?:light|round)houses?|(?:wind)?mills?|silos?|(?:\w*[a-z])?towers?|huts?|yurts?)\b", re.I)  # a front alone can't tell it
SQUARE = re.compile(r"\b(?:square|church|chapel|bell)\b", re.I)
SIDES = 16                        # of something round
ROOFS = "flat", "gable", "hip", "long"  # "gable": its front goes up to a point; "hip": the roof itself does; "long": one looks at the slope of the roof, and its ridge goes from left to right


class Seen(NamedTuple):
    """What the picture of a front tells, in dots of the mask"""
    mask: object
    picture: object  # as large as the mask
    left: int        # the walls
    right: int
    top: int         # of everything but what stands on the roof
    eaves: int       # here the walls end
    ground: int
    roof: str        # one of ROOFS
    door: tuple      # left, top, right: it goes down to the ground
    found: bool      # whether a door is painted there
    ridge: tuple     # from which column to which one the top goes
    above: tuple = ()  # ((left, right, top, bottom)) what stands on the roof, such as chimneys. It is no longer in the mask
    teeth: bool = False  # whether that are the teeth of a wall one can stand behind
    whole: object = None  # the mask with what stands on the roof
    shoulder: tuple = ()  # (row, row) where the outline goes out below a tower: here the roof of the nave behind it begins and ends
    turret: int = 0  # the row where a small tower on the gable ends, and the roof itself begins


def rows(mask):
    """[(first, last) or None] for each row of the mask"""
    wide, high = mask.size
    dots, out = mask.load(), []
    for y in range(high):
        those = [x for x in range(wide) if dots[x, y] > 127]
        out.append((those[0], those[-1]) if those else None)
    return out


def middle(values):
    values = sorted(values)
    return values[len(values) // 2]


def mean(picture, box):
    """The color of a piece of it. box: left, top, right, bottom"""
    left, top, right, bottom = (round(v) for v in box)
    return tuple(ImageStat.Stat(picture.crop((left, top, max(left + 1, right), max(top + 1, bottom)))).mean[:3])


def apart(one, other):
    """How different two colors are, more by their hue than by their light: a wall in the shade is the same wall"""
    gray = [sum(c) / 3 for c in (one, other)]
    return sum(abs((a - gray[0]) - (b - gray[1])) for a, b in zip(one, other)) + 0.5 * abs(gray[0] - gray[1])


def where_walls_end(those, ground, top):
    """The row in which the roof ends. From the top down the outline grows, and there it goes back in, or stops growing. None if it goes straight up to the top"""
    high, most, last = ground - top, 0, top
    wide = lambda y: those[y][1] - those[y][0] if y <= ground and those[y] else 0
    step, first = max(3, high // 40), middle([wide(y) for y in range(top, top + max(3, high // 40))])
    for y in range(top, ground - high // 6):
        if wide(y) >= most:
            most, last = wide(y), y
        if y - top < 0.05 * high:
            continue
        if wide(y + step) < 0.965 * most and max(wide(k) for k in range(y + step, min(ground, y + 3 * step))) < 0.975 * most:
            return last + 1 if last - top >= 0.05 * high else None
        if most > 1.25 * first and max(wide(k) for k in range(y, min(ground, y + high // 10))) <= 1.012 * wide(y):
            return y
    return None


def by_color(picture, left, right, top, ground):
    """The row in which the roof ends if its edges are straight above the walls: only the colors tell it. None for a flat roof"""
    high, step = ground - top, max(2, (ground - top) // 50)
    lines = [mean(picture, (left + 2, y, right - 2, y + step)) for y in range(top, ground - high // 4, step)]
    best = (0, 0)
    for n in range(max(2, len(lines) // 7), len(lines) - 3):
        whole = lambda some: tuple(sum(c[i] for c in some) / len(some) for i in range(3))
        best = max(best, (apart(whole(lines[1:n]), whole(lines[n:n + len(lines) // 4])), n))
    return top + best[1] * step if best[0] > 38 else None


def standing_out(mask):
    """-> (the mask without them, ((left, right, top, bottom)) of what stands on the roof): it is as wide above as below, and then at once there is much more"""
    wide, high = mask.size
    dots, those = mask.load(), rows(mask)
    there = [y for y, one in enumerate(those) if one]
    top, tall = there[0], there[-1] - there[0]
    widest, open_, out = max(b - a for a, b in filter(None, those)), [], []

    def upright(track):
        """Whether it goes straight up, and is high enough to be something"""
        widths = sorted(b - a + 1 for _, a, b in track[len(track) // 3:])  # above it has a cap or a pot, which grows from dot to dot
        return len(track) >= max(3, 0.022 * tall) and widths[-1] < 0.3 * widest and widths[len(widths) * 9 // 10] <= 1.7 * widths[len(widths) // 10] + 1  # it may have a wider cap
    for y in range(top, top + tall // 2):
        runs, x = [], 0
        while x < wide:
            if dots[x, y] > 127:
                a = x
                while x < wide and dots[x, y] > 127:
                    x += 1
                runs.append((a, x - 1))
            x += 1
        now = []
        for a, b in runs:
            over = [track for track in open_ if track[-1][1] <= b and track[-1][2] >= a]
            if len(over) == 1 and b - a + 1 <= 1.6 * (over[0][-1][2] - over[0][-1][1] + 1) + 2:
                over[0].append((y, a, b))
                now.append(over[0])
            else:
                out += [track for track in over if upright(track)]
                now.append([(y, a, b)])
        open_ = now
    if not out:
        return mask, ()
    left = mask.copy()
    for track in out:
        for y, a, b in track:
            left.paste(0, (a, y, b + 1, y + 1))
    left = carved.largest(left)  # specks of its upper edge hung in the air, and were the top of the house
    return left, tuple(sorted((middle([a for _, a, _ in track]), middle([b for *_, b in track]), track[0][0], track[-1][0] + 1) for track in out))


def shoulder_of(those, eaves, ground):
    """(row, row) between which the outline goes out below a tower, or ()"""
    high, wide = ground - eaves, lambda y: those[min(y, ground)][1] - those[min(y, ground)][0]
    step = max(3, high // 30)
    usual = middle([wide(y) for y in range(eaves + step, eaves + max(2 * step, high // 4))])
    for y in range(eaves + step, ground - high // 5):
        if wide(y + step) > 1.1 * usual and max(wide(k) for k in range(y, ground - high // 20)) > 1.3 * usual:
            end = max(range(y, ground - high // 20), key=wide)
            return y, end
    return ()


def turret_on(those, top, ground):
    """The row above which a small tower stands on the gable, such as that of the bell of a chapel, or 0: it goes up straight, and below it the roof grows wider from row to row"""
    tall, wide = ground - top, lambda y: those[y][1] - those[y][0] if those[y] else 0
    walls = middle([wide(y) for y in range(ground - tall // 4, ground - tall // 25)])
    under = next((y for y in range(top, ground) if wide(y) > 0.42 * walls), ground)
    if under - top < 0.12 * tall:
        return 0
    usual = middle([wide(y) for y in range((top + under) // 2, under - tall // 20)] or [0])
    end = next((y for y in range((top + under) // 2, under) if wide(y) > 1.12 * usual and all(wide(k) >= wide(y) for k in range(y, under))), 0)
    if not end or end - top < 0.1 * tall or usual < 0.55 * max(wide(y) for y in range(top, end)) or min(wide(y) for y in range((top + end) // 2, end)) < 0.75 * max(wide(y) for y in range((top + end) // 2, end)):
        return 0  # a spire grows wider all the way
    return end if 0.07 * tall < next((y for y in range(end, ground) if wide(y) > 0.97 * walls), ground) - end < 0.6 * tall else 0  # on a flat roof the lantern of a lighthouse stands


def without_step(mask):
    """The mask without the step before the door: it reaches a few dots further down than the walls, and then the foot of the house was as wide as its step"""
    those = rows(mask)
    there = [y for y, one in enumerate(those) if one]
    tall = there[-1] - there[0]
    walls = middle([b - a for a, b in filter(None, those[there[-1] - tall // 6:there[-1] - tall // 25])] or [0])
    foot = next((y for y in range(there[-1], there[-1] - tall // 20, -1) if those[y] and those[y][1] - those[y][0] > 0.85 * walls), there[-1])
    if foot < there[-1]:
        mask = mask.copy()
        mask.paste(0, (0, foot + 1, *mask.size))
    return mask


def without_shadow(picture, mask):
    """The mask without the shadow that a house throws on the ground. Its walls are upright, so what sticks out beside them only near the ground is none of it, and the house ends where its stones end"""
    those, (wide, high) = rows(mask), mask.size
    there = [y for y, one in enumerate(those) if one]
    top, ground = there[0], there[-1]
    tall = ground - top
    band = [those[y] for y in range(ground - tall * 3 // 10, ground - tall // 20) if those[y]]
    if not band:
        return mask
    left, right = sorted(a for a, _ in band)[len(band) * 4 // 5], sorted(b for _, b in band)[len(band) // 5]  # where it is narrowest: higher up there may be eaves, and below its shadow
    light = picture.convert("L").load()
    feet = []
    for x in range(left + 2, right - 1, max(1, (right - left) // 60)):
        feet.append(next((y for y in range(min(high - 2, ground), ground - tall // 7, -1) if abs(light[x, y + 1] - light[x, y]) > 22 or abs(light[x, y] - light[x, y - 1]) > 22), ground))
    foot, out, plain_ = min(ground, middle(feet)), mask.copy(), 0
    out.paste(0, (0, foot + 1, wide, high))
    for y in range(foot, ground - tall * 3 // 10, -1):
        if those[y] and left - those[y][0] <= 1 and those[y][1] - right <= 1:
            plain_ += 1
            if plain_ > max(3, tall // 40):  # from here up these are its walls
                break
            continue
        plain_ = 0
        out.paste(0, (0, y, left, y + 1))
        out.paste(0, (right + 1, y, wide, y + 1))
    return out


def door_in(picture, left, right, eaves, ground):
    """(left, top, right) of the painted door, and whether there is one: an upright piece that stands on the ground, is of another color than the wall on both sides of it, and lies near the middle"""
    wide, high = right - left, ground - eaves
    small, page = picture.convert("RGB").filter(ImageFilter.MedianFilter(3)), None
    step = max(1, wide // 90)
    columns = range(left, right, step)
    bright = sum(mean(small, (left, eaves + high // 10, right, ground - high // 20))) / 3  # most doors are darker than their wall, and the white between two beams is not
    best = None
    for tall in (high * n // 20 for n in range(7, 20)):
        if tall < 8:
            continue
        band = ground - tall, ground - max(1, high // 30)
        page = [mean(small, (x, band[0], x + step, band[1])) for x in columns]
        over = mean(small, (left, max(eaves, band[0] - tall // 3), right, band[0])) if band[0] - eaves > 3 else None
        for w in range(max(3, round(tall * 0.34 / step)), round(tall * 0.85 / step) + 1):
            beside = max(2, w // 3)
            for n in range(beside, len(page) - w - beside):
                at = (n + w / 2) / len(page)
                if not 0.2 < at < 0.8:
                    continue
                inside = tuple(sum(c[i] for c in page[n:n + w]) / w for i in range(3))
                sides = [tuple(sum(c[i] for c in some) / len(some) for i in range(3)) for some in (page[n - beside:n], page[n + w:n + w + beside])]
                steps = min(apart(page[n], page[n - 1]), apart(page[n + w - 1], page[n + w]))
                mixed = sum(apart(one, inside) for one in page[n:n + w]) / w  # a door is of one color, and a wall between two beams is not
                worth = min(apart(inside, one) for one in sides) + 0.7 * steps - 0.8 * mixed - 160 * abs(at - 0.5) + max(-15, min(15, 0.25 * (bright - sum(inside) / 3))) + (0.3 * min(60, apart(inside, over)) if over else 0)
                if best is None or worth > best[0]:
                    best = worth, (left + n * step, ground - tall, left + (n + w) * step)
    if best and best[0] > 18:
        x0, y0, x1 = best[1]
        quarter = max(1, (x1 - x0) // 4)
        color = mean(small, (x0 + quarter, y0 + (ground - y0) // 4, x1 - quarter, ground - high // 20))
        while y0 > eaves + high // 20 and apart(mean(small, (x0 + quarter, y0 - 2, x1 - quarter, y0)), color) < 16:  # the round top of its arch belongs to it
            y0 -= 1
        return (x0, y0, x1), True
    usual = min(0.24 * wide, 0.4 * high)
    return (round((left + right) / 2 - usual / 2), round(ground - 1.5 * usual), round((left + right) / 2 + usual / 2)), False


def look(picture):
    """Reads the picture of a front -> Seen"""
    whole = carved.cut_out(picture)
    small = picture.convert("RGB").resize(whole.size, Image.Resampling.BOX) if whole.size != picture.size else picture.convert("RGB")
    whole = without_step(without_shadow(small, whole))
    mask, above = standing_out(whole)
    teeth = len(above) >= 3 and max(one[2] for one in above) - min(one[2] for one in above) < whole.height // 20
    if teeth:  # all of the wall below them is straight, also where broad ones at its corners reach further down
        top = min(bottom for *_, bottom in above)
        mask.paste(255, (min(one[0] for one in above), top, max(one[1] for one in above) + 1, max(one[3] for one in above) + 1))
        above = tuple((a, b, high_, top) for a, b, high_, _ in above)
    those = rows(mask)
    there = [y for y, one in enumerate(those) if one]
    top, ground = there[0], there[-1]
    high, widest = ground - top, max(b - a for a, b in those[top:ground + 1] if b is not None)
    feet = [those[y] for y in range(ground - max(4, high // 4), ground - high // 25) if those[y]]
    left, right = middle([a for a, _ in feet]), middle([b for _, b in feet])
    if (low := middle([b - a for a, b in filter(None, those[ground - max(2, high // 60):ground + 1])])) < 0.55 * (right - left):
        raise ValueError("this house isn't seen straight from the front: it stands on a corner, or its ground isn't level" if low else "no house stands there")
    turret = 0 if teeth else turret_on(those, top, ground)
    eaves = where_walls_end(those, ground, turret or top)
    near = those[min(ground, top + max(2, high // 50))]
    ridge = near
    if teeth or turret:
        eaves = eaves if turret else None
    elif eaves is None and near[1] - near[0] > 0.8 * widest:
        eaves = by_color(small, left, right, top, ground)
    if eaves is None or eaves - top < 0.07 * high:
        roof, eaves, turret = "flat", top, 0
    elif turret:
        roof = "gable"
    elif near[1] - near[0] > 0.33 * widest:
        roof = "long"
    else:
        x, y = (near[0] + near[1]) // 2, eaves - (eaves - top) * 2 // 5
        half = max(2, (those[y][1] - those[y][0]) // 6)
        inside, wall = mean(small, (x - half, y, x + half, eaves - (eaves - top) // 12)), mean(small, (left + 2, eaves + (ground - eaves) // 12, right - 2, eaves + (ground - eaves) // 3))
        edge = those[y][0]
        covering = mean(small, (edge + 1, y, edge + max(3, (those[y][1] - edge) // 14), y + max(2, high // 40)))
        x = (those[y][1] - those[y][0]) // 4
        beside = [mean(small, (at - half // 2, y, at + half // 2, eaves - (eaves - top) // 12)) for at in ((near[0] + near[1]) // 2 - x, (near[0] + near[1]) // 2 + x)]  # a window in the middle is no wall
        roof = "gable" if min(apart(one, wall) for one in (inside, *beside)) < 12 or apart(inside, wall) <= apart(inside, covering) else "hip"
    door, found = door_in(small, left, right, eaves, ground)
    return Seen(mask, small, left, right, top, eaves, ground, roof, door, found, ridge, above, teeth, whole, shoulder_of(those, eaves, ground) if roof == "hip" else (), turret)


def over_door(seen):
    """Whether the roof shows something else above the door than beside it, such as a small gable or a dormer: that belongs to the front alone"""
    y0, y1, (x0, _, x1) = seen.eaves - (seen.eaves - seen.top) // 4, seen.eaves - 2, seen.door
    there = rows(seen.mask)[y0]
    if y1 - y0 < 3 or not there:
        return False
    return apart(mean(seen.picture, (x0, y0, x1, y1)), mean(seen.picture, (there[0] + 2, y0, max(there[0] + 4, (there[0] + x0) // 2), y1))) > 22


def tiles_of(seen, tall=0.0):
    """(wide, deep) in tiles of 10 m that the house needs, so that the door has its size"""
    wide = max(b - a for a, b in filter(None, rows(seen.mask))) * scale_of(seen, tall, (99, 99, 24.0))
    return (1, 1) if wide < 10.5 or not seen.found and not tall else (2, 1) if seen.roof == "long" or seen.roof == "flat" else (2, 2)


def scale_of(seen, tall=0.0, most=(9.0, 9.0, 24.0)):
    """Meters for one dot. The painted door has to vanish in the hole for the door of the game. tall: the height that was told. most: how wide, deep and high it may be"""
    x0, y0, x1 = seen.door
    out = tall / (seen.ground - seen.top) if tall else min(2 * DOOR / (x1 - x0), TALL / (seen.ground - y0))
    wide = max(b - a for a, b in filter(None, rows(seen.mask)))
    if seen.roof != "flat" or seen.ground - seen.top:
        out = max(out, (TALL + 0.15) / (seen.ground + 1 - (seen.top if seen.roof in ("flat", "gable") else seen.eaves)))
    return min(out, most[0] / wide, most[2] / (seen.ground - seen.top))


class Made:
    """Faces sorted by what is on them. A spot is (x, y, z) in meters, and where it lies on the picture is told with it"""
    def __init__(self):
        self.by = {}

    def face(self, spots, laid, what):
        """A flat face with no corner that goes in, counterclockwise as one looks at it"""
        kept = [n for n in range(len(spots)) if math.dist(spots[n], spots[n - 1]) > 1e-6]  # at a ridge or a point two corners are one
        spots, laid = [spots[n] for n in kept], [laid[n] for n in kept]
        if len(spots) < 3:
            return
        across = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
        out = (0.0, 0.0, 0.0)
        for a, b in zip(spots, spots[1:] + spots[:1]):
            out = tuple(o + c for o, c in zip(out, across(a, b)))
        long = math.hypot(*out)
        if long < 1e-7:
            return
        known, normals, where, faces = self.by.setdefault(what, ([], [], [], []))
        first = len(known)
        known += [tuple(map(float, spot)) for spot in spots]
        normals += [tuple(c / long for c in out)] * len(spots)
        where += laid
        faces += [(first, first + n, first + n + 1) for n in range(1, len(spots) - 1)]

    def parts(self, looks):
        """looks: {what: glb.Material}"""
        return [glb.Part(looks[what], *those, "building") for what, those in self.by.items()]


def edges_of(those, top, bottom, near):
    """The outline between two rows with only the corners that it needs: [(row, left, right)] from below to the top, its rows common to both sides"""
    spans = [(y, *those[y]) for y in range(top, bottom + 1) if those[y]]

    def kept(side):
        keep, todo = {0, len(spans) - 1}, [(0, len(spans) - 1)]
        while todo:
            a, b = todo.pop()
            (y0, x0), (y1, x1) = ((spans[n][0], spans[n][side]) for n in (a, b))
            off = lambda n: abs(spans[n][side] - x0 - (x1 - x0) * (spans[n][0] - y0) / max(1, y1 - y0))
            if b - a > 1 and off(at := max(range(a + 1, b), key=off)) > near:
                keep.add(at)
                todo += [(a, at), (at, b)]
        return keep
    return [(spans[n][0], float(spans[n][1]), spans[n][2] + 1.0) for n in sorted(kept(1) | kept(2), reverse=True)]


def without_door(page, seen):
    """The picture with its wall where the door was: for the back of the house, and for its sides"""
    page, times = page.copy(), page.width / seen.mask.width
    x0, y0, x1 = seen.door
    wide, left, right = x1 - x0, x0 - seen.left, seen.right - x1
    room = max(3, wide // 3)  # a door has a frame. Half of it reached into the windows beside it, and they faded away
    need, high = wide + 2 * room, [round(v * times) for v in (y0 - room, seen.ground + 1)]
    from_, to = (seen.left + 1, x0 - room) if left >= right else (x1 + room, seen.right - 1)
    if to - from_ < 3:
        return page
    strip = page.crop((round(from_ * times), high[0], round(to * times), high[1]))  # the wall right beside it, and again the other way around until it is enough
    piece, at = Image.new("RGB", (round(need * times), strip.height)), 0
    for n in range(piece.width // strip.width + 1):
        piece.paste(strip if n % 2 else strip.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (at, 0))
        at += strip.width
    soft, edge = Image.new("L", piece.size, 0), max(1, round(room * times * 0.6))
    soft.paste(255, (edge, edge, piece.width - edge, piece.height))
    page.paste(piece, (round((x0 - room) * times), high[0]), soft.filter(ImageFilter.GaussianBlur(edge / 2)))
    return page


def plain_wall(page, seen):
    """-> (a picture that goes on at every edge, how many dots of the mask it covers): the piece of the wall on which there is least, and that piece mirrored"""
    times, high = page.width / seen.mask.width, seen.ground - seen.eaves
    size = max(6, round(min(0.3 * high, 0.22 * (seen.right - seen.left))))
    small, spots = seen.picture.convert("L"), []
    for y in range(seen.eaves + max(2, high // 12), max(seen.eaves + max(3, high // 12 + 1), seen.ground - high // 10 - size), max(1, size // 5)):
        for x in range(seen.left + 2, max(seen.left + 3, seen.right - size - 2), max(1, size // 5)):
            if x + size <= seen.door[0] - 1 or x >= seen.door[2] + 1 or y + size < seen.door[1]:
                here = small.crop((x, y, x + size, y + size))
                quarters = [ImageStat.Stat(here.crop(box)).mean[0] for box in ((0, 0, size // 2, size // 2), (size // 2, 0, size, size // 2), (0, size // 2, size // 2, size), (size // 2, size // 2, size, size))]
                spots.append((ImageStat.Stat(here).stddev[0] + max(quarters) - min(quarters), x, y))
    _, x, y = min(spots, default=(0, seen.left + 1, seen.eaves + high // 4))
    piece = page.crop([round(v * times) for v in (x, y, x + size, y + size)]).resize((128, 128), Image.Resampling.LANCZOS)
    out = Image.new("RGB", (256, 256))
    for n, one in enumerate((piece, piece.transpose(Image.Transpose.FLIP_LEFT_RIGHT))):
        out.paste(one, (128 * n, 0))
        out.paste(one.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (128 * n, 128))
    return out, 2 * size


def shingles(color, size=256):
    """A roof of that color whose rows go on at every edge: nobody painted the roof behind a gable"""
    import random
    chance, page, many, high = random.Random(5), Image.new("RGB", (size, size)), 8, size // 8
    dots = page.load()
    for row in range(8):
        light = [chance.uniform(0.82, 1.1) for _ in range(many)]
        for y in range(high):
            deep = 0.62 if y < 2 else 0.86 + 0.16 * y / high
            for x in range(size):
                at = (x + (size // many // 2 if row % 2 else 0)) % size
                seam = 0.72 if at % (size // many) < 2 else 1.0
                much = light[at * many // size] * deep * seam * chance.uniform(0.94, 1.05)
                dots[x, row * high + y] = tuple(min(255, round(c * much)) for c in color)
    return page


class House:
    """Puts the faces together. at(x, y) in dots -> meters"""
    def __init__(self, seen, scale, deep, round_):
        self.seen, self.scale, self.round = seen, scale, round_
        self.middle = (seen.door[0] + seen.door[2]) / 2  # the door of the game hangs in the middle of a tile
        self.half, self.made, self.those, self.covers = deep / 2, Made(), rows(seen.mask), 2.0  # covers: how many meters the plain wall goes on

    def x(self, column):
        return (column - self.middle) * self.scale

    def z(self, row):
        return (self.seen.ground + 1 - row) * self.scale

    def row(self, z):
        return self.seen.ground + 1 - z / self.scale

    def on(self, x, z, flipped=False):
        """Where a spot of the front lies on the picture"""
        column, row = x / self.scale + self.middle, self.row(z)
        return min(0.999, max(0.001, column / self.seen.mask.width)), min(0.999, max(0.001, 1 - row / self.seen.mask.height))

    def strips(self, top, bottom, more=()):
        """[(z0, left0, right0, z1, left1, right1)] of the outline between two rows, in meters. more: heights at which it is cut, too"""
        near = 0.006 * (self.seen.ground - self.seen.top)
        line = [(self.z(y + 1 if n == 0 and bottom == self.seen.ground else y), self.x(a), self.x(b)) for n, (y, a, b) in enumerate(edges_of(self.those, top, bottom, near))]
        for z in more:
            for n, (low, high) in enumerate(zip(line, line[1:])):
                if low[0] + 1e-3 < z < high[0] - 1e-3:
                    t = (z - low[0]) / (high[0] - low[0])
                    line.insert(n + 1, (z, *(a + (b - a) * t for a, b in zip(low[1:], high[1:]))))
                    break
        return [(*low, *high) for low, high in zip(line, line[1:]) if high[0] - low[0] > 1e-4]

    def wall(self, x0, z0, x1, z1, x2, z2, x3, z3, y, back=False):
        """A piece of the front, or of the back, whose corners go around from the lower left one"""
        spots = [(x0, y, z0), (x1, y, z1), (x2, y, z2), (x3, y, z3)]
        laid = [self.on(x, z) for x, _, z in spots]
        self.made.face(*((spots, laid, "front") if not back else (spots[::-1], laid[::-1], "plain")))

    def front(self, some, y):
        """The front, with the hole for the door of the game in it"""
        for z0, a0, b0, z1, a1, b1 in some:
            if z1 <= TALL + 1e-6 and a0 < -DOOR and b0 > DOOR:
                self.wall(a0, z0, -DOOR, z0, -DOOR, z1, a1, z1, y)
                self.wall(DOOR, z0, b0, z0, b1, z1, DOOR, z1, y)
            else:
                self.wall(a0, z0, b0, z0, b1, z1, a1, z1, y)

    def hole(self, y):
        """What lies behind the hole for the door"""
        back, near, dark = y + DEEP, self.on(-DOOR - 0.12, 1.5), (0.5, 0.5)
        for spots in ([(-DOOR, y, 0), (-DOOR, back, 0), (-DOOR, back, TALL), (-DOOR, y, TALL)], [(DOOR, back, 0), (DOOR, y, 0), (DOOR, y, TALL), (DOOR, back, TALL)], [(-DOOR, back, TALL), (DOOR, back, TALL), (DOOR, y, TALL), (-DOOR, y, TALL)]):
            self.made.face(spots, [near] * 4, "front")
        self.made.face([(-DOOR, back, 0), (DOOR, back, 0), (DOOR, back, TALL), (-DOOR, back, TALL)], [dark] * 4, "dark")

    def beside(self, y):
        """(column, column) of the piece of wall left or right of the door, whichever is wider: the sides of the house are made of it"""
        seen = self.seen
        room = max(2, (seen.door[2] - seen.door[0]) // 8)
        left, right = (seen.left + 1, seen.door[0] - room), (seen.door[2] + room, seen.right - 1)
        return max(left, right, key=lambda one: one[1] - one[0])

    def side(self, x0, z0, x1, z1, left, y0=None, y1=None, y2=None, y3=None):
        """A piece of a side wall, from the front to the back. It shows the wall beside the door, and then that wall again the other way around."""
        y0, y1, y2, y3 = (-self.half if y0 is None else y0), (self.half if y1 is None else y1), (self.half if y2 is None else y2), (-self.half if y3 is None else y3)
        first, last = self.beside(0)
        piece = max(0.3, (last - first) * self.scale)
        many = max(1, round(2 * self.half / piece))
        for n in range(many):
            t0, t1 = n / many, (n + 1) / many
            mix = lambda a, b, t: a + (b - a) * t
            spots = [(x0, mix(y0, y1, t0), z0), (x0, mix(y0, y1, t1), z0), (x1, mix(y3, y2, t1), z1), (x1, mix(y3, y2, t0), z1)]
            u0, u1 = ((first, last) if n % 2 == 0 else (last, first))
            laid = [(u / self.seen.mask.width, self.on(0, z)[1]) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
            self.made.face(*((spots[::-1], laid[::-1]) if left else (spots, laid)), "plain")

    def blank(self, spots):
        """Wall without anything on it, where nobody painted what is there"""
        flat = max(spot[1] for spot in spots) - min(spot[1] for spot in spots) < 1e-6  # not only the first two: at the ridge they can be one
        self.made.face(spots, [((x if flat else y) / self.covers, z / self.covers) for x, y, z in spots], "wall")

    def cover(self, spots, what="roof"):
        """A piece of roof or floor whose picture goes on and on"""
        a, b, *_, d = spots
        long, up = math.dist(a, b) or 1, math.dist(a, d)
        if what == "roof":
            self.made.face(spots, [(b_, c) for b_, c in zip((0, long / 2.4, long / 2.4, 0), (0, 0, up / 2.4, up / 2.4))], what)
        else:
            self.made.face(spots, [(0.5, 0.5)] * len(spots), what)

    def pushed(self, some, hole=True):
        """A body with the outline of the front all the way to the back: walls where it goes up, and roof where it leans in"""
        y = self.half
        self.front(some, -y)
        for z0, a0, b0, z1, a1, b1 in some:
            self.wall(a0, z0, b0, z0, b1, z1, a1, z1, y, True)
            under_roof = self.seen.roof == "gable" and z0 > self.z(self.seen.eaves) - 0.05
            for x0, x1, left in ((a0, a1, True), (b0, b1, False)):
                out = (x0 - x1) if left else (x1 - x0)  # so far it goes outward on its way up
                if -out > 0.35 * (z1 - z0) or under_roof and out <= 0:
                    self.cover([(x0, y, z0), (x0, -y, z0), (x1, -y, z1), (x1, y, z1)] if left else [(x0, -y, z0), (x0, y, z0), (x1, y, z1), (x1, -y, z1)])
                elif out > 0.35 * (z1 - z0):
                    self.cover([(x0, y, z0), (x0, -y, z0), (x1, -y, z1), (x1, y, z1)] if left else [(x0, -y, z0), (x0, y, z0), (x1, y, z1), (x1, -y, z1)], "under")
                else:
                    self.side(x0, z0, x1, z1, left)
        *_, z, a, b = some[-1]
        self.cover([(a, -y, z), (b, -y, z), (b, y, z), (a, y, z)], "roof" if self.seen.roof == "gable" else "under")
        if hole:
            self.hole(-y)

    @staticmethod
    def pointed(some):
        """The same strips with the two sides of the last one led on until they meet: a tower stands over the ridge there"""
        z0, a0, b0, z1, a1, b1 = some[-1]
        lean = max(0.3, (z1 - z0) / max(0.05, (a1 - a0 + b0 - b1) / 2))
        return [*some, (z1, a1, b1, z1 + (b1 - a1) / 2 * lean, (a1 + b1) / 2 - 0.02, (a1 + b1) / 2 + 0.02)]

    def turret(self, some):
        """A small tower on the front end of the ridge, as deep as it is wide and with a roof of its own. The picture shows none of its sides, so they look like its front"""
        deep = max(b - a for _, a, b, *_ in some)
        y0, y1 = -self.half - 0.06, -self.half + deep
        low = some[0][0]
        for z0, a0, b0, z1, a1, b1 in some:
            self.wall(a0, z0, b0, z0, b1, z1, a1, z1, y0)
            laid = [self.on(x, z) for x, z in ((b0, z0), (a0, z0), (a1, z1), (b1, z1))]
            self.made.face([(b0, y1, z0), (a0, y1, z0), (a1, y1, z1), (b1, y1, z1)], laid, "front")
            for x0, x1, left in ((a0, a1, True), (b0, b1, False)):
                spots = [(x0, y1, z0), (x0, y0, z0), (x1, y0, z1), (x1, y1, z1)] if left else [(x0, y0, z0), (x0, y1, z0), (x1, y1, z1), (x1, y0, z1)]
                out = (x0 - x1) if left else (x1 - x0)
                if -out > 0.35 * (z1 - z0):
                    self.cover(spots)
                elif out > 0.35 * (z1 - z0):
                    self.cover(spots, "under")
                else:
                    self.made.face(spots, [self.on(x, z) for x, z in ((a0, z0), (b0, z0), (b1, z1), (a1, z1))], "front")
        self.cover([(some[0][1], y1, low), (some[0][2], y1, low), (some[0][2], y0, low), (some[0][1], y0, low)], "under")

    def nave(self, some, tower, high):
        """The body behind a tower: its roof goes on from the shoulders to a ridge, which stays below the eaves of the tower. some: its strips, the shoulders last. tower: how deep the tower is"""
        y = self.half
        *_, z, a, b = some[-1]
        z0, a0, b0 = some[-1][:3]
        lean = (z - z0) / max(0.05, (a - a0 + b0 - b) / 2)
        ridge = min(high - 0.3, z + (b - a) / 2 * lean)
        x = (a + b) / 2
        self.pushed(some)
        if ridge > z + 0.1:
            self.blank([(b, y, z), (a, y, z), (x, y, ridge)])
            self.cover([(b, -y + tower, z), (b, y, z), (x, y, ridge), (x, -y + tower, ridge)])
            self.cover([(a, y, z), (a, -y + tower, z), (x, -y + tower, ridge), (x, y, ridge)])

    def tower(self, some, deep):
        """Four walls that stand on something, flush with its front"""
        y = self.half
        self.front(some, -y)
        for z0, a0, b0, z1, a1, b1 in some:
            self.wall(a0, z0, b0, z0, b1, z1, a1, z1, deep - y, True)
            for x0, x1, left in ((a0, a1, True), (b0, b1, False)):
                spots, laid = [(x0, -y, z0), (x0, deep - y, z0), (x1, deep - y, z1), (x1, -y, z1)], [self.on(x, z) for x, z in ((a0, z0), (b0, z0), (b1, z1), (a1, z1))]
                self.made.face(*((spots[::-1], laid[::-1]) if left else (spots, laid)), "front")

    def tapered(self, some, y, c=0.0, plain=False):
        """A roof that closes on all four sides, and each of them looks like the front. c: where its middle is, from the front to the back. plain: its front shows something over the door, which the others have not"""
        widest = max(b - a for _, a, b, *_ in some)
        deep = lambda a, b: y * (b - a) / widest
        for z0, a0, b0, z1, a1, b1 in some:
            d0, d1 = deep(a0, b0), deep(a1, b1)
            front, over = [(a0, z0), (b0, z0), (b1, z1), (a1, z1)], [self.on(x, z) for x, z in ((a0, z0), (b0, z0), (b1, z1), (a1, z1))]
            ys, others = (-d0, -d0, -d1, -d1), "roof" if plain else "front"
            sides = [[(x, c - d, z) for (x, z), d in zip(front, ys)][::-1], [(b0, c - d0, z0), (b0, c + d0, z0), (b1, c + d1, z1), (b1, c - d1, z1)], [(a0, c + d0, z0), (a0, c - d0, z0), (a1, c - d1, z1), (a1, c + d1, z1)]]
            self.made.face([(x, c + d, z) for (x, z), d in zip(front, ys)], over, "front")
            for n, spots in enumerate(sides):
                if plain:  # rows of shingles that go on around it
                    middle_ = tuple(sum(s[i] for s in spots) / 4 for i in range(3))
                    self.made.face(spots, [((s[1] - middle_[1] if n else s[0]) / 2.4, s[2] / 2.0) for s in spots], others)
                else:
                    self.made.face(spots, over[::-1] if n == 0 else over, others)
        z, a, b = some[0][:3]
        self.cover([(a, c + y, z), (b, c + y, z), (b, c - y, z), (a, c - y, z)], "under")
        *_, z, a, b = some[-1]
        if b - a > 0.05:
            d = deep(a, b)
            self.cover([(a, c - d, z), (b, c - d, z), (b, c + d, z), (a, c + d, z)], "under")

    def long(self, some, over=0.4):
        """A roof whose slope one looks at, with its ridge from left to right"""
        low, high, reach = some[0][0], some[-1][3], self.half + over
        deep = lambda z: reach * (high - z) / (high - low)
        for z0, a0, b0, z1, a1, b1 in some:
            d0, d1 = deep(z0), deep(z1)
            spots, laid = [(a0, -d0, z0), (b0, -d0, z0), (b1, -d1, z1), (a1, -d1, z1)], [self.on(x, z) for x, z in ((a0, z0), (b0, z0), (b1, z1), (a1, z1))]
            self.made.face(spots, laid, "front")
            self.made.face([(x, -y, z) for x, y, z in spots][::-1], laid[::-1], "front")
            for x0, x1, left in ((a0, a1, True), (b0, b1, False)):
                if abs(x0 - x1) > 0.3 * (z1 - z0):  # it leans in: there is roof on this side, too
                    spots = [(x0, d0, z0), (x0, -d0, z0), (x1, -d1, z1), (x1, d1, z1)]
                    self.cover(spots if left else [spots[n] for n in (1, 0, 3, 2)], "roof")
                else:
                    spots = [(x0, -d0, z0), (x0, d0, z0), (x1, d1, z1), (x1, -d1, z1)]
                    self.blank(spots[::-1] if left else spots)
        z, a, b = some[0][:3]
        self.cover([(a, reach, z), (b, reach, z), (b, -reach, z), (a, -reach, z)], "under")

    def block(self, left, right, top, bottom):
        """What stands on the roof: a chimney in the middle of it, and the teeth of a wall all around"""
        x0, x1, z0, z1 = self.x(left), self.x(right + 1), self.z(bottom) - (0.0 if self.seen.teeth else 0.9), self.z(top)
        half, laid = min((x1 - x0) / 2, 0.25 if self.seen.teeth else 9), [self.on(x, z) for x, z in ((x0, self.z(bottom)), (x1, self.z(bottom)), (x1, z1), (x0, z1))]

        def box(x0, y0, x1, y1):
            for (xa, ya), (xb, yb) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                self.made.face([(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)], laid, "front")
            self.made.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [laid[3]] * 4, "front")
        if not self.seen.teeth:
            return box(x0, -half, x1, half)
        for y in (-self.half, self.half - 2 * half):
            box(x0, y, x1, y + 2 * half)
        ends = self.x(min(one[0] for one in self.seen.above)), self.x(max(one[1] for one in self.seen.above) + 1)
        share = ((x0 + x1) / 2 - ends[0]) / (ends[1] - ends[0])
        if 0.12 < share < 0.88:
            y = (share - 0.5) * 2 * self.half
            for x in (ends[0], ends[1] - 2 * half):
                box(x, y - (x1 - x0) / 2, x + 2 * half, y + (x1 - x0) / 2)

    def drum(self, some):
        """Something round: its picture is laid on it from the front, and from the back as well. Where the door is, it has a flat piece"""
        low = next((b - a) / 2 for z0, a, b, *_ in some)
        first = math.asin(min(0.85, (DOOR + 0.12) / low))
        eaves, porch = self.z(self.seen.eaves), self.seen.roof == "hip" and over_door(self.seen)
        angles = [-first, *(first + (math.tau - 2 * first) * n / (SIDES - 1) for n in range(SIDES))]  # from the front on, around to the front
        for z0, a0, b0, z1, a1, b1 in some:
            (m0, r0), (m1, r1) = (((a + b) / 2, (b - a) / 2) for a, b in ((a0, b0), (a1, b1)))
            if z0 < TALL + 0.05 and z1 <= TALL + 0.25:
                m0 = m1 = 0.0
                r0 = r1 = low
            at = lambda m, r, angle, z: (m + r * math.sin(angle), -r * math.cos(angle), z)
            for n, (one, other) in enumerate(zip(angles, angles[1:])):
                spots = [at(m0, r0, one, z0), at(m0, r0, other, z0), at(m1, r1, other, z1), at(m1, r1, one, z1)]
                squeezed = lambda x, m, r, a, b: (a + b) / 2 + (x - m) / max(r, 1e-6) * (b - a) / 2 * 0.97
                laid = [self.on(squeezed(x, m, r, a, b), z) for (x, _, z), m, r, a, b in zip(spots, (m0, m0, m1, m1), (r0, r0, r1, r1), (a0, a0, a1, a1), (b0, b0, b1, b1))]
                behind = math.cos((one + other) / 2) < 0
                if n == 0 and z1 <= TALL + 1e-6:
                    y = spots[0][1]
                    for x0, x1 in ((spots[0][0], -DOOR), (DOOR, spots[1][0])):
                        self.wall(x0, z0, x1, z0, x1, z1, x0, z1, y)
                elif porch and behind and z0 > eaves - 0.05:  # what the roof shows over the door belongs to the front alone
                    self.made.face(spots, [(r * angle / 2.4, z / 2.0) for r, angle, z in ((r0, one, z0), (r0, other, z0), (r1, other, z1), (r1, one, z1))], "roof")
                else:
                    self.made.face(spots, laid, "plain" if behind else "front")
        self.hole(-low * math.cos(first))


def material(name, picture=None, color=(1, 1, 1, 1)):
    return glb.Material(name, color, picture and picture.convert("RGBA"), False)


def linear(color, much=1.0):
    return (*((min(255, v * much) / 255) ** 2.2 for v in color), 1.0)


def house(picture, words="", deep=0.0, tall=0.0, most=None, seen=None):
    """-> ([glb.Part], Seen, meters for one dot) of the house whose front is on the picture, with its door in the middle and its ground at 0. words: "round" and "tower" make it round. deep, tall: in meters,
    if somebody said that"""
    seen = seen or look(picture)
    many = tiles_of(seen, tall)
    most = most or (10.0 * many[0] - 1, 10.0 * many[1] - 1, 24.0)
    size = scale_of(seen, tall, most)
    wall = (seen.right - seen.left) * size
    round_ = bool(ROUND.search(words)) and not SQUARE.search(words) and seen.roof in ("hip", "flat")
    if not deep:
        deep = wall * {"gable": 1.1, "hip": 1.0, "long": 0.72, "flat": 0.85}[seen.roof]
    deep = min(max(deep, 2.4), most[1] - (1.0 if seen.roof == "long" else 0.2))
    b = House(seen, size, deep, round_)
    page = carved.skin(picture.convert("RGB"), seen.whole or seen.mask)
    if max(page.size) > 1024:
        page = page.resize([round(v * 1024 / max(page.size)) for v in page.size], Image.Resampling.LANCZOS)
    wall_page, dots = plain_wall(page, seen)
    b.covers, cuts = dots * size, (TALL,)
    if round_:
        b.drum(b.strips(seen.top, seen.ground, (*cuts, TALL + 0.2)))
    elif seen.turret:
        b.pushed(b.pointed(b.strips(seen.turret, seen.ground, cuts)))
        b.turret(b.strips(seen.top, seen.turret))
    elif seen.roof in ("gable", "flat"):
        b.pushed(b.strips(seen.top, seen.ground, cuts))
    elif seen.shoulder:
        nave, walls, some = b.strips(seen.shoulder[0], seen.ground, cuts), b.strips(seen.eaves, seen.shoulder[0]), b.strips(seen.top, seen.eaves)
        broad = walls[0][2] - walls[0][1]
        b.nave(nave, broad, b.z(seen.eaves))
        b.tower(walls, broad)
        b.tapered(some, (some[0][2] - some[0][1]) / 2, broad / 2 - b.half)
    else:
        b.pushed(b.strips(seen.eaves, seen.ground, cuts))
        some = b.strips(seen.top, seen.eaves)
        b.tapered(some, deep / 2 * (some[0][2] - some[0][1]) / wall, plain=over_door(seen)) if seen.roof == "hip" else b.long(some)
    for left, right, top, bottom in seen.above:
        b.block(left, right, top, bottom)
    if seen.roof == "gable":
        y = seen.eaves - (seen.eaves - (seen.turret or seen.top)) // 2
        edge = b.those[y]
        color = mean(seen.picture, (edge[0] + 1, y - 2, edge[0] + max(3, (edge[1] - edge[0]) // 16), y + 3))
        if apart(color, mean(seen.picture, (seen.left + 2, seen.eaves + 2, seen.right - 2, seen.eaves + (seen.ground - seen.eaves) // 4))) < 14:  # a gable of bricks up to its edge hides the roof
            color = (92, 88, 90)
    elif seen.roof == "flat":
        color = mean(seen.picture, (seen.left + 2, seen.top + 1, seen.right - 2, seen.top + max(3, (seen.ground - seen.top) // 14)))
    else:
        color = mean(seen.picture, (seen.ridge[0] + 1, seen.top + (seen.eaves - seen.top) // 4, seen.ridge[1], seen.eaves - (seen.eaves - seen.top) // 5))
    looks = {"front": material("front", page), "plain": material("plain", without_door(page, seen)), "wall": material("wall", wall_page), "roof": material("roof", shingles(color)), "under": material("under", None, linear(color, 0.55)),
             "dark": material("dark", None, (0.01, 0.01, 0.012, 1))}
    return b.made.parts(looks), seen, size
