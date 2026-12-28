"""A model with the shape of a picture: the outline of what is painted there, with a thickness, and the paint of the picture on it. No shape of the game stands in for it. A picture shows one side, so what one sees from
there is the picture itself; how deep each part is follows from what it is: a blade has a ridge, a shaft is round, the head of a hammer is a block, that of an axe a wedge.
All rows and columns here are dots of a small mask of the thing, which stands upright: row 0 is its top, the end that one holds is below"""
import colorsys
import functools
import math

import glb
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

LONG = 420       # the thing is looked at with so many dots for its length
LEND = 2.6       # so many times as bright a shadow that is painted on gets at most
MIRRORS = 70     # of 255: so much the brightest metal mirrors
CORNERS = 0.011  # an outline may be so far beside the painted one, in parts of the length
STRING = 0.0022  # half of how thick the string of a bow is, in parts of its length
KINDS = "blade", "hammer", "axe", "mace", "pole", "staff", "bow", "shield"


# ---- what belongs to the thing -----------------------------------------------------------------------------------------
def ground(small):
    """The color of the ground at each spot, for it is seldom the same everywhere: from what is seen along the edge"""
    wide, high, cells = *small.size, 5
    middle = lambda spots: tuple(sorted(small.getpixel(spot)[n] for spot in spots)[len(spots) // 2] for n in range(3))
    edge = [(x, y) for x in range(wide) for y in (0, 1, high - 2, high - 1)] + [(x, y) for y in range(high) for x in (0, 1, wide - 2, wide - 1)]
    usual, page = middle(edge), Image.new("RGB", (cells, cells))
    for n in range(cells):
        for m in range(cells):
            some = [(x, y) for x, y in edge if x * cells // wide == n and y * cells // high == m]
            color = middle(some) if some else usual
            page.putpixel((n, m), color if max(abs(a - b) for a, b in zip(color, usual)) < 40 else usual)  # the thing itself may touch the edge
    for n in range(1, cells - 1):
        for m in range(1, cells - 1):
            sides = [page.getpixel(spot) for spot in ((0, m), (cells - 1, m), (n, 0), (n, cells - 1))]
            page.putpixel((n, m), tuple(sum(side[i] for side in sides) // 4 for i in range(3)))
    return page.resize(small.size, Image.Resampling.BILINEAR)


def see_through(picture):
    """The outline that a picture brings along: where it is see-through there is nothing. None if it has none"""
    if picture.mode not in ("RGBA", "LA", "PA") and "transparency" not in picture.info:
        return None
    clear = picture.convert("RGBA").getchannel("A")
    return clear if sum(clear.histogram()[:40]) > 0.02 * clear.width * clear.height else None


def cut_out(picture, stands=False):
    """-> its mask, smaller than the picture: white where the thing is. The ground is what one reaches from the edge without crossing a line. stands: it stands on the ground,
    so a soft shadow lies under it, which is no part of it. A blade that lies flat has none, and its steel is as gray as one"""
    times = max(1, max(picture.size) // LONG)
    if clear := see_through(picture):
        mask = clear.resize((picture.width // times, picture.height // times), Image.Resampling.BOX).point(lambda v: 255 * (v > 127))
        return there(largest(ImageChops.invert(flooded(ImageChops.invert(mask)))))
    small = picture.convert("RGB").resize((picture.width // times, picture.height // times), Image.Resampling.BOX)
    around, (wide, high) = ground(small), small.size
    most = strongest(ImageChops.difference(small, around)).filter(ImageFilter.MedianFilter(3))
    rim = sorted([most.getpixel((x, y)) for x in range(wide) for y in (0, high - 1)] + [most.getpixel((x, y)) for y in range(high) for x in (0, wide - 1)])
    near = min(26, max(9, rim[len(rim) * 9 // 10] * 2 + 4))
    reached = flooded(most.point(lambda v: 255 * (v <= near)))
    if stands:
        unshaded(reached, small.convert("L"), ImageChops.subtract(strongest(small), weakest(small)), around)
    mask = ImageChops.invert(reached).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MedianFilter(5))
    return there(largest(mask))


def there(mask):
    if not mask.getbbox():
        raise ValueError("Nothing in this picture stands out from what is behind it, so nothing was made. It takes a picture of the thing by itself, whole, on a plain ground of another color")
    return mask


def unshaded(reached, light, gray, around):
    """Goes on from the ground into the shadow of the thing: gray like the ground, and darker from dot to dot, but nowhere all at once. That happens at the edge of the thing"""
    usual, pale = ImageStat.Stat(around.convert("L")).mean[0], ImageStat.Stat(ImageChops.subtract(strongest(around), weakest(around))).mean[0] + 10
    (wide, high), free, shine, tint = light.size, reached.load(), light.load(), gray.load()
    todo = [(n % wide, n // wide) for n, v in enumerate(ImageChops.darker(reached, ImageChops.invert(reached).filter(ImageFilter.MaxFilter(3))).get_flattened_data()) if v]
    while todo:
        x, y = todo.pop()
        here = shine[x, y]
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < wide and 0 <= b < high and not free[a, b] and tint[a, b] <= pale and shine[a, b] > 0.42 * usual and abs(shine[a, b] - here) <= (5 if shine[a, b] > 0.93 * usual else 12):
                free[a, b] = 255
                todo.append((a, b))


def strongest(picture):
    red, green, blue = picture.split()
    return ImageChops.lighter(ImageChops.lighter(red, green), blue)


def weakest(picture):
    red, green, blue = picture.split()
    return ImageChops.darker(ImageChops.darker(red, green), blue)


def flooded(free):
    """White where one gets from the edge through what is white"""
    page = Image.new("L", (free.width + 2, free.height + 2), 255)
    page.paste(free.point(lambda v: 255 * (v > 127)), (1, 1))
    ImageDraw.floodfill(page, (0, 0), 128)
    return page.crop((1, 1, page.width - 1, page.height - 1)).point(lambda v: 255 * (v == 128))


def largest(mask):
    """Only the largest piece of it: a spark or a leaf beside the thing is no part of it"""
    page, best = mask.point(lambda v: 255 * (v > 127)), (0, None)
    while (box := page.point(lambda v: 255 * (v == 255)).getbbox()):
        y = box[1]
        x = next(x for x in range(box[0], box[2]) if page.getpixel((x, y)) == 255)
        ImageDraw.floodfill(page, (x, y), 100)
        piece = page.point(lambda v: 255 * (v == 100))
        best = max(best, (piece.histogram()[255], piece), key=lambda one: one[0])
        page = page.point(lambda v: 0 if v == 100 else v)
    return best[1] or mask


def gaps(picture, mask, most=0.3):
    """White where one looks through the thing: the ground is seen again inside of it, as between an axe and its shaft or in the links of a chain. None if nowhere. Light steel has a color like it, but
    the ground is even"""
    if clear := see_through(picture):
        out = ImageChops.darker(clear.resize(mask.size, Image.Resampling.BOX).point(lambda v: 255 * (v < 100)), mask.filter(ImageFilter.MinFilter(3)))
        return out.filter(ImageFilter.MaxFilter(3)) if out.histogram()[255] > 0.002 * mask.histogram()[255] else None
    small = picture.convert("RGB").resize(mask.size, Image.Resampling.BOX)
    outside = mask.filter(ImageFilter.MaxFilter(9)).point(lambda v: 255 * (v < 128))
    if not outside.getbbox():
        return None
    usual, spread = (getattr(ImageStat.Stat(small, outside), name) for name in ("mean", "stddev"))
    like = strongest(ImageChops.difference(small, Image.new("RGB", small.size, tuple(round(v) for v in usual)))).point(lambda v: 255 * (v < 14))
    page, out = ImageChops.darker(like, mask.filter(ImageFilter.MinFilter(3))), Image.new("L", mask.size)
    while (box := page.getbbox()):
        x = next(x for x in range(box[0], box[2]) if page.getpixel((x, box[1])))
        ImageDraw.floodfill(page, (x, box[1]), 100)
        hole = page.point(lambda v: 255 * (v == 100))
        page = page.point(lambda v: 255 * (v == 255))
        seen = ImageStat.Stat(small, hole)
        if hole.histogram()[255] > 5 and max(abs(a - b) for a, b in zip(seen.mean, usual)) < 7 and max(seen.stddev) < max(4.5, 1.5 * max(spread)):
            out.paste(255, mask=hole)
    much = out.histogram()[255] / max(1, mask.histogram()[255])
    return out.filter(ImageFilter.MaxFilter(3)) if 0.002 < much < most else None


# ---- how it stands, and its parts ----------------------------------------------------------------------------------------
def across(mask):
    """How many dots of each row belong to the thing"""
    column = mask.point(lambda v: 255 * (v > 127)).resize((1, mask.height), Image.Resampling.BOX)
    return [round(v * mask.width / 255) for v in column.get_flattened_data()]


def turned_by(mask, kind):
    """How many quarter turns to the left bring the thing upright, standing on the end that one holds. A shield stays as it is painted"""
    if kind == "shield":
        return 0
    left, top, right, bottom = mask.getbbox()
    lies = right - left > bottom - top
    each = across(mask.transpose(Image.Transpose.ROTATE_270) if lies else mask)
    rows = [y for y, n in enumerate(each) if n]
    middle = (rows[0] + rows[-1]) / 2
    if kind == "bow":  # both of its ends are alike
        return 3 * lies
    if kind == "blade":  # its guard is near the hand
        down = max(rows, key=lambda y: each[y]) < middle
    else:  # and the head of all others far from it
        down = sum(y * n for y, n in enumerate(each)) / sum(each) > middle
    return (3 * lies + 2 * down) % 4


def turned_round(picture, quarters):
    return picture.transpose((Image.Transpose.ROTATE_90, Image.Transpose.ROTATE_180, Image.Transpose.ROTATE_270)[quarters % 4 - 1]) if quarters % 4 else picture


def upright(picture, mask, kind):
    """The two with the thing standing on the end that one holds -> (picture, mask), cut to it"""
    turns = turned_by(mask, kind)
    picture, mask = turned_round(picture, turns), turned_round(mask, turns)
    times, box, room = picture.width / mask.width, mask.getbbox(), 6
    box = max(0, box[0] - room), max(0, box[1] - room), min(mask.width, box[2] + room), min(mask.height, box[3] + room)
    return picture.crop(tuple(round(v * times) for v in box)), mask.crop(box)


def mirrored(picture, mask, middle, kind):
    """A single edge points to the left, as in the game: the other way around if the picture has it on the right -> (picture, mask, middle)"""
    if kind not in ("axe", "pole"):
        return picture, mask, middle
    page = mask.point(lambda v: 255 * (v > 127))
    left, right = (page.crop(box).histogram()[255] for box in ((0, 0, round(middle), mask.height), (round(middle), 0, mask.width, mask.height)))
    if right <= 1.1 * left:
        return picture, mask, middle
    return *(one.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for one in (picture, mask)), mask.width - middle


def spans(mask, y):
    """[(left, right)] of what belongs to the thing in a row"""
    row, out, start = mask.crop((0, y, mask.width, y + 1)).get_flattened_data(), [], None
    for x, v in enumerate([*row, 0]):
        if v > 127 and start is None:
            start = x
        elif v <= 127 and start is not None:
            out.append((start, x))
            start = None
    return out


def core(mask, middle):
    """{row: (left, right)} of what is around the shaft in each row, and not of what stands beside it"""
    out = {}
    for y in range(mask.height):
        if some := spans(mask, y):
            out[y] = min(some, key=lambda one: 0 if one[0] <= middle < one[1] else min(abs(one[0] - middle), abs(one[1] - middle)))
    return out


def shaft_of(mask):
    """(the column of its middle, half of how thick it is) of what one holds: the thin part"""
    each = across(mask)
    rows = [y for y, n in enumerate(each) if n]
    long, low = [y for y in rows if spans(mask, y)], len(rows)
    lower = long[low // 3:low * 19 // 20] or long  # the head is above
    wide = sorted(each[y] for y in lower)[len(lower) // 4]
    thin = [y for y in lower if each[y] <= 1.35 * wide] or lower
    middles = sorted((one[0] + one[-1]) / 2 for y in thin if (one := [v for pair in spans(mask, y) for v in pair]))
    return middles[len(middles) // 2], wide / 2


def bands(line, near):
    """[(first row, last row)] of parts one above the other: where the outline steps in or out, a new one begins. line: {row: how wide it is there}"""
    rows = sorted(line)
    low, high = rows[0], rows[-1]
    level = lambda a, b: (some := sorted(line.get(y, 0) for y in range(max(low, a), min(high, b) + 1)))[len(some) // 2]
    step = lambda y: abs((a := level(y - 2 * near, y - near // 2)) - (b := level(y + near // 2, y + 2 * near))) / max(a, b, 1)
    cuts, y = [low], low + 2 * near
    while y < high - 2 * near:
        if step(y) > 0.16:
            best = max(range(y, min(high - 2 * near, y + 3 * near)), key=step)
            if best - cuts[-1] > 2 * near:
                cuts.append(best)
            y = best + 3 * near
        else:
            y += 1
    return list(zip(cuts, [*(c - 1 for c in cuts[1:]), high]))


def rows_of(mask, first, last, more=0, below=True):
    """These rows alone, and the last ones again a little further, so that no gap is seen between two parts. below: at its lower end, too"""
    out = Image.new("L", mask.size)
    out.paste(mask.crop((0, first, mask.width, last + 1)), (0, first))
    for n in range(1, more + 1):
        for y, by in ((first - n, first), (last + n, last))[:1 + below]:
            if 0 <= y < mask.height:
                out.paste(mask.crop((0, by, mask.width, by + 1)), (0, y))
    return out


def guard_of(each, top, end):
    """(first row, last row) of what lies across between the blade and the grip of a sword. Without one the last row stands before the first, and the grip begins behind it"""
    long = end - top + 1
    usual = lambda a, z: (some := sorted(each[max(top, a):min(end, z) + 1]) or [1])[len(some) // 2]
    low = range(top + round(0.35 * long), end - round(0.06 * long))
    widest = max(low, key=lambda y: each[y])
    beside = max(usual(widest - round(0.14 * long), widest - round(0.05 * long)), usual(widest + round(0.05 * long), widest + round(0.14 * long)))
    if each[widest] > 1.2 * beside:
        first = last = widest
        while first - 1 > top and each[first - 1] > 1.12 * beside:
            first -= 1
        while last + 1 < end and each[last + 1] > 1.12 * beside:
            last += 1
        return first, last
    near = max(3, long // 40)  # a blade that is broader than its guard: where it gets narrow
    step = max(low, key=lambda y: usual(y - 2 * near, y - 1) / max(1, usual(y + 1, y + 2 * near)))
    if usual(step - 2 * near, step - 1) < 1.15 * usual(step + 1, step + 2 * near):
        step = end - round(0.22 * long)
    return step + 1, step


def sides(mask, first, last, middle, thin, more=3):
    """The wings of a head on both sides of its shaft -> [mask]. They reach into the shaft, which hides where they begin"""
    whole, out, into = rows_of(mask, first, last, 0), [], round(0.4 * thin)
    for box in ((0, 0, round(middle) + into, mask.height), (round(middle) - into, 0, mask.width, mask.height)):
        side = Image.new("L", mask.size)
        side.paste(whole.crop(box), box[:2])
        beyond = side.crop((0, 0, round(middle - 1.15 * thin), mask.height) if box[0] == 0 else (round(middle + 1.15 * thin), 0, mask.width, mask.height))
        if beyond.histogram()[255] > 0.8 * thin * thin:
            out.append(largest(side))
    return out


def pieces(mask):
    """Each piece of it by itself"""
    page = mask.point(lambda v: 255 * (v > 127))
    while (box := page.getbbox()):
        ImageDraw.floodfill(page, (next(x for x in range(box[0], box[2]) if page.getpixel((x, box[1]))), box[1]), 100)
        yield page.point(lambda v: 255 * (v == 100))
        page = page.point(lambda v: 255 * (v == 255))


def strung(picture, mask):
    """A bow that stands upright, with its string at the right: what is painted between the two is ground -> (picture, the mask of its stave, the column of the grip, half of how thick that is, the mask of the string or None)"""
    if inside := gaps(picture, mask, 0.98):
        mask = ImageChops.subtract(mask, inside)
    long, string = mask.getbbox()[3] - mask.getbbox()[1], None
    wide = 2 * round(0.008 * long) + 1
    stout = mask.filter(ImageFilter.MinFilter(wide)).filter(ImageFilter.MaxFilter(wide)).filter(ImageFilter.MaxFilter(3))
    thin = ImageChops.subtract(mask, stout)
    for piece in pieces(thin):  # what is thinner than a stave, and long: a string. It is straight, so what else hangs on it, such as a thin tip, is no part of it
        first, last = piece.getbbox()[1], piece.getbbox()[3] - 1
        if last - first > 0.3 * long:
            rows = {y: some for y in range(first, last + 1) if (some := spans(piece, y))}
            at = [sorted(sum(one) / 2 for y in part for one in rows.get(y, ()))  for part in (range(first + (last - first) // 4, (first + last) // 2), range((first + last) // 2, last - (last - first) // 4))]
            if all(at):
                (x, other), quarter = (some[len(some) // 2] for some in at), (last - first) / 4
                line, slope = Image.new("L", mask.size), (other - x) / quarter
                ends = [(x + (y - first - 1.5 * quarter) * slope, y) for y in (first, last)]
                ImageDraw.Draw(line).line(ends, 255, wide)
                line = ImageChops.darker(piece, line)
                string = ImageChops.lighter(string, line) if string else line
    stave = largest(ImageChops.subtract(mask, string)) if string else mask
    top, end = stave.getbbox()[1], stave.getbbox()[3]
    hold = range(round(top + 0.46 * (end - top)), round(top + 0.54 * (end - top)))
    beyond = [sum(one) / 2 for y in ((string.getbbox()[1], string.getbbox()[3] - 1) if string else (top + 2, end - 3)) for one in spans(string or stave, y)[:1]]
    if sum(beyond) / len(beyond) < sum(sum(one) / 2 for y in hold for one in spans(stave, y)[:1]) / len(hold):
        picture, stave, string = (one and one.transpose(Image.Transpose.FLIP_LEFT_RIGHT) for one in (picture, stave, string))
    hand = [spans(stave, y)[-1] for y in hold if spans(stave, y)]  # what stands before the grip, such as a ring for the arrow, isn't held
    middle, thin = (sorted(some)[len(some) // 2] for some in ([(a + b) / 2 for a, b in hand], [(b - a) / 2 for a, b in hand]))
    return picture, stave, middle, thin, string


def nocks(stave, string):
    """((x, y) where the string begins, (x, y) where it ends): where it is painted, or at the ends of the stave"""
    if string:
        top, end = string.getbbox()[1], string.getbbox()[3] - 1
        if end - top > 0.7 * (stave.getbbox()[3] - stave.getbbox()[1]):
            return tuple((sum(spans(string, y)[0]) / 2, y) for y in (top, end))
    top, end = stave.getbbox()[1], stave.getbbox()[3] - 1
    room = round(0.03 * (end - top))
    return tuple(max(((right, y) for y in rows for _, right in spans(stave, y)[-1:]), default=(0, rows[0])) for rows in (range(top + 1, top + room), range(end - room, end)))


def parted(mask, kind, middle, thin):
    """[(what it is like: turned, block, ball, wedge, blade, guard or plate, its mask)] of a thing that stands upright"""
    inner, each = core(mask, middle), across(mask)
    rows = sorted(inner)
    top, end, long, near = rows[0], rows[-1], rows[-1] - rows[0] + 1, max(3, len(rows) // 70)
    if kind == "shield":
        return [("plate", mask)]
    if kind == "bow":
        return [("stave", mask)]
    if kind == "blade":
        first, last = guard_of(each, top, end)
        beside, hand = Image.new("L", mask.size), round(0.14 * long)
        if last >= first:
            beside.paste(rows_of(mask, first, last), (0, 0))
            for y in [*range(max(top, first - hand), first), *range(last + 1, min(end, last + hand) + 1)]:  # horns of a guard that is bent reach along the blade or the grip
                for left, right in spans(mask, y):
                    if (left, right) != inner.get(y):
                        beside.paste(255, (left, y, right, y + 1))
        blade = Image.new("L", mask.size)
        for y in range(top, min(first, last) + 1):
            if y in inner:
                blade.paste(255, (inner[y][0], y, inner[y][1], y + 1))
        return [("blade", rows_of(blade, top, min(first, last), 3)), *([("guard", largest(beside))] if last >= first else []), ("turned", rows_of(mask, last + 1, end, 3, False))]
    wide = {y: each[y] for y in rows}
    found, heads = bands(wide, near), []
    for a, z in found:
        some = sorted(wide.get(y, 0) for y in range(a, z + 1))
        split = sum(len(spans(mask, y)) > 1 for y in range(a, z + 1, 2)) > 0.2 * (z - a) / 2
        if some[len(some) // 2] > (1.7 if kind != "staff" else 3.2) * 2 * thin or split and kind != "mace":
            heads = [*heads[:-1], (heads[-1][0], z)] if heads and a - heads[-1][1] < 0.05 * long else [*heads, (a, z)]  # what is between two broad parts belongs to the head, too
    out, at = [], top
    usual = lambda a, z: (some := sorted(wide[y] for y in range(a, min(end, z) + 1) if y in wide) or [0])[len(some) // 2]
    if kind in ("hammer", "mace"):  # a thick knob at the end of the grip is no second head
        heads = [(a, z) for a, z in heads if a < top + 0.5 * long]
    for a, z in heads:
        if a > top and (a - top < 0.06 * long or kind == "mace" and out == [] and a - top < 0.3 * long or out == [] and a - top < 0.3 * long and wide.get(a - 2, 0) > 0.4 * max(wide.get(y, 0) for y in range(a, z + 1))):
            a = top  # its tip: it gets narrower toward it, and no shaft goes on there
        if kind in ("hammer", "mace"):
            if a > at:
                out.append(("turned", rows_of(mask, at, a - 1, 4)))
            while z < end and wide.get(z + 1, 0) > 1.12 * usual(z + near, z + 4 * near):  # the slope under it is still the head: a shaft that began there would get a brim
                z += 1
            out.append(("block" if kind == "hammer" else "ball", largest(rows_of(mask, a, z))))
            at = z + 1
        else:
            out += [("wedge", side) for side in sides(mask, a, z, middle, thin)]
    if kind in ("hammer", "mace"):
        if end - at > 4:
            out.append(("turned", rows_of(mask, max(top, at), end, 6 if heads else 0, False)))
        return out
    stem = Image.new("L", mask.size)  # the shaft goes on through the head
    for y in rows:
        left, right = inner[y]
        within = any(a <= y <= z for a, z in heads)
        left, right = (max(left, round(middle - 1.12 * thin)), min(right, round(middle + 1.12 * thin))) if within else (left, right)
        if right - left > 1:
            stem.paste(255, (left, y, right, y + 1))
    return [("turned", stem), *out]


# ---- outlines --------------------------------------------------------------------------------------------------------------
def ring(mask):
    """The outline of a piece: its corners, one after the other, around it"""
    dots, wide, high = mask.load(), *mask.size
    inside = lambda x, y: 0 <= x < wide and 0 <= y < high and dots[x, y] > 127
    if not (box := mask.point(lambda v: 255 * (v > 127)).getbbox()):
        return []
    start = next((x, box[1]) for x in range(box[0], box[2]) if inside(x, box[1]))
    out, at, way = [], start, (1, 0)  # along the edges between the dots, with the piece at the right hand
    while True:
        out.append(at)
        x, y = at
        left, right = {(1, 0): ((x, y - 1), (x, y)), (0, 1): ((x, y), (x - 1, y)), (-1, 0): ((x - 1, y), (x - 1, y - 1)), (0, -1): ((x - 1, y - 1), (x, y - 1))}[way]
        if inside(*left):
            way = way[1], -way[0]
        elif not inside(*right):
            way = -way[1], way[0]
        at = at[0] + way[0], at[1] + way[1]
        if at == start:
            return out


def simpler(points, near):
    """The same outline with only the corners that it needs"""
    def between(a, b):
        todo, keep = [(a, b)], {a}
        while todo:
            a, b = todo.pop()
            (x0, y0), (x1, y1) = points[a], points[b % len(points)]
            long = math.dist((x0, y0), (x1, y1)) or 1.0
            most, at = max(((abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / long if long > 1 else math.dist((x0, y0), (x, y)), n) for n, (x, y) in enumerate(points[a + 1:b], a + 1)), default=(0, 0))
            if most > near:
                keep.add(at)
                todo += [(a, at), (at, b)]
        return sorted(keep)
    first = max(range(len(points)), key=lambda n: math.dist(points[0], points[n]))
    return [points[n] for n in [*between(0, first), *between(first, len(points))]]


def depths(mask):
    """How far each dot is from the outline -> rows"""
    wide, high = mask.width + 2, mask.height + 2
    page = Image.new("L", (wide, high))
    page.paste(mask, (1, 1))
    rows = [page.crop((0, y, wide, y + 1)).get_flattened_data() for y in range(high)]
    far = [[0.0 if v < 128 else 9e9 for v in row] for row in rows]
    for y in range(1, high):
        row, above = far[y], far[y - 1]
        for x in range(1, wide - 1):
            if row[x]:
                row[x] = min(row[x], row[x - 1] + 1, above[x] + 1, above[x - 1] + 1.414, above[x + 1] + 1.414)
    for y in range(high - 2, -1, -1):
        row, below = far[y], far[y + 1]
        for x in range(wide - 2, 0, -1):
            if row[x]:
                row[x] = min(row[x], row[x + 1] + 1, below[x] + 1, below[x - 1] + 1.414, below[x + 1] + 1.414)
    return [row[1:-1] for row in far[1:-1]]


def area(points):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, [*points[1:], points[0]])) / 2


def filled(points):
    """[three numbers of corners] that fill an outline"""
    left, out, way = list(range(len(points))), [], 1 if area(points) > 0 else -1
    turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(left) > 3:
        best = None
        for n in range(len(left)):
            i, j, k = left[n - 1], left[n], left[(n + 1) % len(left)]
            a, b, c = points[i], points[j], points[k]
            if way * turn(a, b, c) <= 1e-9 or any(all(way * turn(*pair, points[m]) >= -1e-9 for pair in ((a, b), (b, c), (c, a))) for m in left if m not in (i, j, k)):
                continue
            longest = max(math.dist(a, b), math.dist(b, c), math.dist(c, a))
            best = min(best or (longest, n), (longest, n))
        n = best[1] if best else 0
        out.append((left[n - 1], left[n], left[(n + 1) % len(left)]))
        left.pop(n)
    return [face for face in [*out, *([tuple(left)] if len(left) == 3 else [])] if way * turn(*(points[n] for n in face)) > 1e-6]  # what lies folded shows nothing


WAYS = [(math.cos(math.pi * n / 8), math.sin(math.pi * n / 8)) for n in range(16)]


def cap(points, inner):
    """The faces that fill the inner outline. In a thin place its corners can pass each other, and then a face would reach across to where nothing is: so it is filled as the outer one is, whose corners never do"""
    faces, much = filled(inner), lambda faces, some: sum(abs(area([some[n] for n in face])) for face in faces)
    return faces if much(faces, inner) < 1.02 * abs(area(inner)) else filled(points)


def inward(points, far, most):
    """Each corner of the outline moved into the piece, away from its edge, so far as wanted or as there is room -> [(x, y, how much of the way it went)]"""
    high, wide, out = len(far), len(far[0]), []

    def room(x, y):
        a, b = int(x - 0.5), int(y - 0.5)
        if not (0 <= a < wide - 1 and 0 <= b < high - 1):
            return far[min(high - 1, max(0, int(y)))][min(wide - 1, max(0, int(x)))] if 0 <= x < wide and 0 <= y < high else 0.0
        u, v = x - 0.5 - a, y - 0.5 - b
        return (far[b][a] * (1 - u) + far[b][a + 1] * u) * (1 - v) + (far[b + 1][a] * (1 - u) + far[b + 1][a + 1] * u) * v
    for x, y in points:
        here = room(x, y)
        for _ in range(4 * int(most) + 8):
            if here >= most:
                break
            better, nx, ny = max((room(x + dx, y + dy), x + dx, y + dy) for dx, dy in WAYS)
            if better <= here + 0.05:
                break
            here, x, y = better, nx, ny
        out.append((x, y, min(1.0, here / max(most, 1.0))))
    return out


# ---- solids: each gives (spots, where they are on the picture, faces) -------------------------------------------------------------------------
def solid(points, far, profile, lean=None, back=None):
    """A piece with that outline. profile: [(how far in from its edge, how high it is there)] from the edge on. lean: how much of its height it has at a spot. back: where its back is on the picture"""
    n, wall, lean, spots, laid, faces = len(points), profile[0][1], lean or (lambda x, y: 1.0), [], [], []
    rings = [[(x, y, 0.0) for x, y in points], *(inward(points, far, deep) for deep, _ in profile[1:])]
    near = [(x + (ix - x) * 0.12, y + (iy - y) * 0.12) for (x, y), (ix, iy, _) in zip(points, rings[1])]  # the edge shows the thing and not the ground beside it
    into = [(x, y) for x, y, _ in inward(points, far, max(2.0, wall))]  # and its side what is painted beside the edge, as much of it as the side is deep: so nothing is drawn out

    lid = cap(points, [(x, y) for x, y, _ in rings[-1]])

    def add(rows, on):
        spots.extend(rows)
        laid.extend(on)
        return len(spots) - len(rows)
    for side in (1, -1):
        order = (lambda a, b, c: (a, b, c)) if side > 0 else (lambda a, b, c: (a, c, b))
        shown = (lambda some: some) if side > 0 or not back else (lambda some: [back(x, y) for x, y in some])
        belt, rim = add([(x, y, 0.0) for x, y in points], into), add([(x, y, side * wall * lean(x, y)) for x, y in points], near)
        starts = [add([(x, y, side * wall * lean(x, y)) for x, y in points], shown(near))]
        for (_, below), (deep, top), here in zip(profile, profile[1:], rings[1:]):
            starts.append(add([(x, y, side * (below + (top - below) * much) * lean(x, y)) for x, y, much in here], shown([(x, y) for x, y, _ in here])))
        for i in range(n):
            j = (i + 1) % n
            faces += [order(belt + i, belt + j, rim + j), order(belt + i, rim + j, rim + i)]
            for a, b in zip(starts, starts[1:]):
                faces += [order(a + i, a + j, b + j), order(a + i, b + j, b + i)]
        faces += [order(*(starts[-1] + k for k in face)) for face in lid]
    return spots, laid, faces


def stations(mask, near):
    """[(row, left, right)] of what goes around the shaft, only where its outline has a corner"""
    rows = [(y, some[0][0], some[-1][1]) for y in range(mask.height) if (some := spans(mask, y))]
    if len(rows) < 2:
        return []
    keep, todo = {0, len(rows) - 1}, [(0, len(rows) - 1)]
    while todo:
        a, b = todo.pop()
        (y0, *one), (y1, *two) = rows[a], rows[b]
        most, at = max(((max(abs(rows[n][i + 1] - (one[i] + (two[i] - one[i]) * (rows[n][0] - y0) / (y1 - y0))) for i in (0, 1)), n) for n in range(a + 1, b)), default=(0, 0))
        if most > near:
            keep.add(at)
            todo += [(a, at), (at, b)]
    return [rows[n] for n in sorted(keep)]


def turned(rows, thin):
    """What goes around the shaft, from station to station, eight-sided. thin: half of how thick the shaft is; what is thicker is more like a block, and not much deeper than the shaft"""
    spots, laid, faces, around = [], [], [], 10
    for y, left, right in rows:
        middle, half = (left + right) / 2, max(0.5, (right - left) / 2)
        flat = 0.414 if half < 1.12 * thin else 0.62  # how much of a side is level, before it goes around the edge
        deep = min(half, 2 * thin)
        for x, z, on in ((-flat, 1, -flat), (flat, 1, flat), (1, flat, 0.93), (1, 0, 0.93 - flat), (1, -flat, 0.93), (flat, -1, flat), (-flat, -1, -flat), (-1, -flat, -0.93), (-1, 0, flat - 0.93), (-1, flat, -0.93)):
            spots.append((middle + x * half, float(y), z * deep))
            laid.append((middle + on * half, float(y)))
    for n in range(len(rows) - 1):
        for i in range(around):
            j, a, b = (i + 1) % around, n * around, (n + 1) * around
            faces += [(a + i, a + j, b + j), (a + i, b + j, b + i)]
    end = (len(rows) - 1) * around
    return spots, laid, faces + [(0, i + 1, i) for i in range(1, around - 1)] + [(end, end + i, end + i + 1) for i in range(1, around - 1)]


def spikes(mask, x, y, room):
    """[(its tip, how wide its foot is)] of all that sticks out of a ball, by how far the outline reaches in each direction: so two spikes whose feet touch are still two"""
    inside, around = mask.load(), 360
    def reach(n):
        dx, dy, far = math.sin(math.radians(n)), -math.cos(math.radians(n)), room
        while 0 <= (a := int(x + (far + 1) * dx)) < mask.width and 0 <= (b := int(y + (far + 1) * dy)) < mask.height and inside[a, b] > 127:
            far += 1
        return far
    far, out = [reach(n) for n in range(around)], []
    for n in sorted(range(around), key=lambda n: -far[n]):
        long = far[n] - room
        if long < 0.15 * room:
            break
        half = room + 0.5 * long
        ends = [next((k for k in range(1, 45) if far[(n + way * k) % around] < half), 45) for way in (-1, 1)]
        if any(min(abs(n - other), around - abs(n - other)) <= max(*ends, gap) for other, gap, _, _ in out) or any(far[(n + k) % around] > far[n] for k in range(-ends[0], ends[1] + 1)):
            continue
        wide = 2 * half * math.sin(math.radians(min(sum(ends) - 1, 60) / 2))  # half way up it is half as wide as at its foot
        out.append((n, max(ends), (x + far[n] * math.sin(math.radians(n)), y - far[n] * math.cos(math.radians(n))), min(0.6 * room, max(0.12 * room, 2 * wide))))
    return [(tip, wide) for _, _, tip, wide in out]


def flanges(mask, middle, thin, many):
    """The head of a mace whose blades stand around the shaft: each one has the outline of the painted head from the shaft on"""
    beside = mask.copy()
    beside.paste(0, (0, 0, round(middle), mask.height))
    points = simpler([(float(a), float(b)) for a, b in ring(beside)], max(1.0, 0.01 * mask.height))
    stem = Image.new("L", mask.size)  # the shaft in their midst goes up as far as the blade before it, and is never wider than that
    for y, (left, right) in core(mask, middle).items():
        if left <= middle < right:
            stem.paste(255, (round(max(left, middle - 1.2 * thin)), y, round(min(right, middle + 1.2 * thin)), y + 1))
    rows = stations(stem, 1.0)
    if len(points) < 3 or len(rows) < 2:
        return None
    spots, laid, faces = turned(rows, thin)
    plate, on, sides = solid(points, depths(beside), [(0, 0.1 * thin), (0.6 * thin, 0.32 * thin)])
    for n in range(many):
        begin, much, less = len(spots), math.sin(2 * math.pi * n / many), math.cos(2 * math.pi * n / many)
        spots += [(middle + (a - middle) * less - c * much, b, (a - middle) * much + c * less) for a, b, c in plate]
        laid += on
        faces += [tuple(begin + k for k in face) for face in sides]
    return spots, laid, faces


def ball(mask, far, room):
    """A round head: the largest circle in its outline becomes a ball, and what sticks out of it spikes all around. One that isn't round is turned like a shaft, as deep as it is wide"""
    top, high = min((n for n, row in enumerate(far) if max(row) >= room - 0.01)), len(far)
    x, y = far[top].index(max(far[top])) + 0.5, top + 0.5
    stand = spikes(mask, x, y, room)
    if math.pi * room ** 2 < 0.55 * mask.histogram()[255] and len(stand) < 4:
        return turned(stations(mask, 0.05 * room), 1e6) if stations(mask, 1) else None
    spots, laid, faces, around, levels = [], [], [], 14, 8
    for level in range(levels + 1):
        up, half = room * math.cos(math.pi * level / levels), max(0.02 * room, room * math.sin(math.pi * level / levels))
        for n in range(around):
            turn = 2 * math.pi * (n + 0.5) / around
            spots.append((x + half * math.sin(turn), y - up, half * math.cos(turn)))
            laid.append((x + 0.96 * half * math.sin(turn), y - 0.96 * up))
    for level in range(levels):
        for n in range(around):
            m, a, b = (n + 1) % around, level * around, (level + 1) * around
            faces += [(a + n, a + m, b + m), (a + n, b + m, b + n)]
    for tip, wide in stand:
        way = glb.unit((tip[0] - x, tip[1] - y, 0))
        half, foot = wide / 2, (x + 0.93 * room * way[0], y + 0.93 * room * way[1])
        side = -way[1] * half, way[0] * half
        corners = [(foot[0] - side[0], foot[1] - side[1], 0), (foot[0], foot[1], half), (foot[0] + side[0], foot[1] + side[1], 0), (foot[0], foot[1], -half), (*tip, 0)]
        on = [(foot[0] - 0.7 * side[0], foot[1] - 0.7 * side[1]), foot, (foot[0] + 0.7 * side[0], foot[1] + 0.7 * side[1]), foot, (x + 0.97 * (tip[0] - x), y + 0.97 * (tip[1] - y))]
        for turn in (0, 45, 90, 135) if abs(way[0]) > 0.45 else (0, 90):  # and once more all around it, for a picture shows only those at its edge
            begin, much, less = len(spots), math.sin(math.radians(turn)), math.cos(math.radians(turn))
            spots += [(x + (a - x) * less - c * much, b, (a - x) * much + c * less) for a, b, c in corners]
            laid += on
            faces += [(begin + a, begin + (a + 1) % 4, begin + 4) for a in range(4)]
    return spots, laid, faces


def built(kind, mask, middle, thin, near, back=None, blades=0):
    """One part of the thing as a solid, or None if it is only a crumb"""
    if kind == "turned":
        rows = stations(mask, 0.5 * near)
        return turned(rows, thin) if rows else None
    points = simpler([(float(x), float(y)) for x, y in ring(mask)], near * {"stave": 0.3, "plate": 0.4}.get(kind, 1))
    if len(points) < 3 or abs(area(points)) < 12:
        return None
    far, (wide, high) = depths(mask), (max(p[i] for p in points) - min(p[i] for p in points) for i in (0, 1))
    room = max(map(max, far))
    if kind == "block":
        half = 0.31 * min(wide, high)
        return solid(points, far, [(0, 0.62 * half), (0.5 * half, half)])
    if kind == "ball":
        return flanges(mask, middle, thin, blades) if blades else ball(mask, far, room)
    if kind == "stave":
        half = 0.012 * high
        return solid(points, far, [(0, 0.5 * half), (min(0.5 * room, 0.6 * half), half)])
    if kind == "guard":
        half = 1.25 * thin
        return solid(points, far, [(0, 0.55 * half), (min(0.5 * room, 0.5 * half), half)])
    if kind == "blade":
        half = max(0.24 * 2 * room / 2, 1.5)
        return solid(points, far, [(0, 0.12 * half), (0.92 * room, half)])
    if kind == "wedge":
        reach = max(abs(p[0] - middle) for p in points) or 1.0
        return solid(points, far, [(0, 0.5 * thin), (min(0.45 * room, 0.12 * wide + 2), 0.8 * thin)], lambda x, y: max(0.12, 1 - 0.95 * abs(x - middle) / reach))
    return solid(points, far, [(0, 0.03 * wide), (0.05 * wide, 0.045 * wide), (0.5 * room, 0.085 * wide), (0.85 * room, 0.1 * wide)], back=back)  # a plate that is bent a little


def shaded(spots, faces, sharp=0.75):
    """The same with a corner for each face that has one there -> (spots, normals, faces, which spot each of them was). Faces that meet softly are lit as one"""
    away = []
    for a, b, c in faces:
        one, two = ([spots[k][i] - spots[a][i] for i in range(3)] for k in (b, c))
        away.append((one[1] * two[2] - one[2] * two[1], one[2] * two[0] - one[0] * two[2], one[0] * two[1] - one[1] * two[0]))
    here, near = {}, lambda n: tuple(round(v, 5) for v in spots[n])
    for f, face in enumerate(faces):
        for n in face:
            here.setdefault(near(n), []).append(f)
    even, out, normals, new, was, known = [glb.unit(v) for v in away], [], [], [], [], {}
    for f, face in enumerate(faces):
        row = []
        for n in face:
            group = [g for g in here[near(n)] if sum(a * b for a, b in zip(even[f], even[g])) > sharp]
            normal = glb.unit([sum(away[g][i] for g in group) for i in range(3)])
            key = n, tuple(round(v, 2) for v in normal)
            if key not in known:
                known[key] = len(out)
                out.append(spots[n])
                normals.append(normal)
                was.append(n)
            row.append(known[key])
        new.append(tuple(row))
    return out, normals, new, was


# ---- its paint and its light -----------------------------------------------------------------------------------------------
def skin(picture, mask):
    """The paint of the thing, also a little beyond its outline, so that no edge of the model shows the ground of the picture"""
    whole = mask.resize(picture.size, Image.Resampling.BICUBIC).point(lambda v: 255 * (v > 150)).filter(ImageFilter.MinFilter(5))
    small = max(8, picture.width // 10), max(8, picture.height // 10)
    held = Image.composite(picture, Image.new("RGB", picture.size), whole).resize(small, Image.Resampling.BOX)
    much = whole.resize(small, Image.Resampling.BOX)
    colors = {(x, y): tuple(min(255, round(v * 255 / m)) for v in held.getpixel((x, y))) for y in range(small[1]) for x in range(small[0]) if (m := much.getpixel((x, y))) > 24}
    around = Image.new("RGB", small, tuple(round(v) for v in ImageStat.Stat(picture, whole).mean) if whole.getbbox() else (128, 128, 128))
    for _ in range(3):  # from what is known outward
        more = {}
        for x, y in {(x + a, y + b) for x, y in colors for a in (-1, 0, 1) for b in (-1, 0, 1)} - colors.keys():
            if 0 <= x < small[0] and 0 <= y < small[1]:
                by = [colors[a, b] for a in (x - 1, x, x + 1) for b in (y - 1, y, y + 1) if (a, b) in colors]
                more[x, y] = tuple(round(sum(c[i] for c in by) / len(by)) for i in range(3))
        colors |= more
    for spot, color in colors.items():
        around.putpixel(spot, color)
    return Image.composite(picture, around.resize(picture.size, Image.Resampling.BICUBIC), whole)


def ground_of(picture):
    """Which band of the picture its ground is strong in, as 1 for a green one, or None where the ground has no strong color"""
    edge = Image.new("L", picture.size, 255)
    ImageDraw.Draw(edge).rectangle((3, 3, picture.width - 4, picture.height - 4), fill=0)
    ground = ImageStat.Stat(picture.convert("RGB"), edge).median
    most = ground.index(max(ground))
    return most if ground[most] > 1.6 * max(1, *(ground[n] for n in range(3) if n != most)) else None


def without_ground(page, mask, most):
    """The paint without what shone onto it from a ground of a strong color, and its mask without the spots where that ground is seen, as between the spikes of a mace"""
    if most is None:
        return page, mask
    bands = list(page.split())
    others = ImageChops.lighter(*(bands[n] for n in range(3) if n != most))
    seen = ImageChops.subtract(bands[most], others).point(lambda v: 255 * (v > 24)).filter(ImageFilter.MaxFilter(5))
    bands[most] = ImageChops.darker(bands[most], others)
    return Image.merge("RGB", bands), ImageChops.subtract(mask, seen.resize(mask.size, Image.Resampling.BOX))


def hue(color):
    """(its place on the wheel of colors in degrees, how strong it is, how bright, both 0 to 1)"""
    return tuple(v * n for v, n in zip(colorsys.rgb_to_hsv(*(v / 255 for v in color[:3])), (360, 1, 1)))


def lights(page, mask, color=None, size=512):
    """The spots of the paint that shine, such as runes: a picture of them alone on a see-through ground, or None. color: the one that the user named for them, else the brightest strong one"""
    small = page.resize((max(8, round(page.width * size / page.height)), size), Image.Resampling.LANCZOS)
    there, dots = mask.resize(small.size, Image.Resampling.BILINEAR).load(), small.load()
    seen = {(x, y): hue(dots[x, y]) for y in range(small.height) for x in range(small.width) if there[x, y] > 200}
    strong = {spot: h for spot, (h, much, bright) in seen.items() if much > 0.5 and bright > 0.6}
    if color is None:
        wheel = [0] * 12
        for h in strong.values():
            wheel[int(h // 30) % 12] += 1
        wanted = wheel.index(max(wheel)) * 30 + 15
    else:
        wanted = hue(color)[0]
    away = lambda h: abs((h - wanted + 180) % 360 - 180)
    lit = {spot for spot, h in strong.items() if away(h) < 45}
    if not 0.0008 * len(seen) < len(lit) < 0.3 * len(seen):  # none, or the whole thing has that color: then it is its paint
        return None
    much = Image.new("L", small.size)
    for (x, y), (h, s, v) in seen.items():
        if away(h) < 55:
            much.putpixel((x, y), max(0, min(255, round(255 * min((s - 0.3) / 0.25, (v - 0.4) / 0.25)))))
    tone = tuple(sum(dots[spot][i] for spot in lit) // len(lit) for i in range(3))
    out = Image.composite(small, Image.new("RGB", small.size, tone), much).convert("RGBA")
    out.putalpha(much.filter(ImageFilter.GaussianBlur(0.6)))
    return out


def lifted(part, shown, high=0.0015):
    """The faces of a part on which such lights lie, a little above it, as a part that shines by itself, or None"""
    clear, faces = shown.getchannel("A"), []
    for face in part.faces:
        (left, top), (right, bottom) = (tuple(pick(part.laid[n][i] if i == 0 else 1 - part.laid[n][i] for n in face) * shown.size[i] for i in (0, 1)) for pick in (min, max))
        box = max(0, int(left)), max(0, int(top)), min(shown.width, math.ceil(right) + 1), min(shown.height, math.ceil(bottom) + 1)
        if box[0] < box[2] and box[1] < box[3] and clear.crop(box).getextrema()[1] > 90:
            faces.append(face)
    used = sorted({n for face in faces for n in face})
    at = {n: k for k, n in enumerate(used)}
    return glb.Part(glb.Material("light", (1, 1, 1, 1), shown, True), [tuple(p + high * v for p, v in zip(part.spots[n], part.normals[n])) for n in used], [part.normals[n] for n in used],
                    [part.laid[n] for n in used], [tuple(at[n] for n in face) for face in faces], "light") if faces else None


def evened(page, mask, parts, glow=None):
    """The paint without most of the shadow on the sides that look down or away: the game's own light darkens these once more, and they would be black. A crack stays dark, and so does what has another color.
    glow: (red, green, blue) of runes that shine: what is red in the shadow because of them is still metal"""
    small, near = (max(8, page.width // 8), max(8, page.height // 8)), hue(glow)[0] if glow else None
    look, much, lent = page.resize(small, Image.Resampling.BOX), Image.new("L", small), Image.new("L", small)
    gray, wide = functools.reduce(ImageChops.darker, look.split()), max(1.0, small[1] / 90)
    for what, alone in parts:
        there = alone.resize(small, Image.Resampling.BOX).point(lambda v: 255 * (v > 200))
        if not there.getbbox():
            continue
        broad = lambda band: Image.composite(band, Image.new(band.mode, small), there).filter(ImageFilter.GaussianBlur(wide)).load()
        share, plain, color, inside = broad(there), broad(gray), broad(look), there.load()
        dots = [(x, y) for y in range(small[1]) for x in range(small[0]) if inside[x, y]]
        level = {spot: max(1.0, plain[spot] * 255 / share[spot]) for spot in dots}
        usual = sorted(level.values())[len(dots) * 6 // 10]
        tone = [sorted(color[spot][i] * 255 / share[spot] for spot in dots)[len(dots) * 6 // 10] for i in range(3)]
        for spot in dots:
            c = color[spot]
            alike = max(0.0, 1 - 9 * sum(abs(v / max(1, sum(c)) - part / max(1, sum(tone))) for v, part in zip(c, tone)))
            if near is not None and what != "turned" and abs((hue(c)[0] - near + 180) % 360 - 180) < 15:  # brown is near red, and no metal
                alike = min(1.0, 1.5 * (1 - max(c) / 255))
            goal = 0.9 * usual
            if level[spot] < goal:
                more = min(LEND, goal / level[spot]) - 1
                much.putpixel(spot, round(255 * more / LEND * alike))
                lent.putpixel(spot, round(0.85 * (goal - level[spot] * (1 + more)) * alike))
    much, lent = (one.filter(ImageFilter.GaussianBlur(2 * wide)).resize(page.size, Image.Resampling.BICUBIC) for one in (much, lent))
    more = ImageChops.multiply(functools.reduce(ImageChops.darker, page.split()), much).point(lambda v: min(255, round(v * LEND)))  # only what is gray in it, or the red would burn
    return ImageChops.add(page, Image.merge("RGB", [ImageChops.add(more, lent)] * 3))


def mirroring(page, mask, parts, shown=None):
    """How little each spot of the paint mirrors, 255 for not at all, or None. Metal does so a little: a blade and its guard, and on a head or a shield what is gray or golden. What is gripped doesn't,
    nor do runes that shine (shown)"""
    small = max(8, page.width // 4), max(8, page.height // 4)
    of_metal, sure = Image.new("L", small), Image.new("L", small)
    for what, alone in parts:
        if what != "turned":
            of_metal.paste(255, mask=(solid := alone.resize(small, Image.Resampling.BOX).point(lambda v: 255 * (v > 128))))
            sure.paste(255 * (what in ("blade", "guard")), mask=solid)
    dots, there, sure = page.resize(small, Image.Resampling.BOX).load(), of_metal.load(), sure.load()
    for y in range(small[1]):
        for x in range(small[0]):
            if there[x, y]:
                (tone, much, most), golden = hue(dots[x, y]), 0.0
                if 28 < tone < 56 and most > 0.4:
                    golden = 0.8
                plain = 1.0 if sure[x, y] else max(golden, min(1.0, (0.42 - much) / 0.2))
                there[x, y] = round(255 * plain * (0.35 + 0.65 * most))
    if shown:
        of_metal = ImageChops.multiply(of_metal, ImageChops.invert(shown.getchannel("A").resize(small, Image.Resampling.BOX)))
    if ImageStat.Stat(of_metal).mean[0] < 2:
        return None
    return of_metal.filter(ImageFilter.GaussianBlur(1)).point(lambda v: 255 - round(MIRRORS * v / 255))


def plain_back(page, mask, wide=0.25):
    """The page with a strip at its right for the back of a shield, which nobody painted: boards in the color of its rim -> (the page, how much of its width is the picture)"""
    edge = ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(9)))
    rim = tuple(round(v) for v in ImageStat.Stat(page.resize(mask.size, Image.Resampling.BOX), edge.point(lambda v: 255 * (v > 127))).mean)
    more = round(page.width * wide)
    out = Image.new("RGB", (page.width + more, page.height), tuple(round(v * 0.72) for v in rim))
    out.paste(page, (0, 0))
    draw, board = ImageDraw.Draw(out), more / 6
    for n in range(6):
        x = page.width + n * board
        draw.rectangle((x + 1, 0, x + board, page.height), fill=tuple(round(v * (0.62 + 0.09 * (n * 7 % 3))) for v in rim))
        draw.line((x, 0, x, page.height), fill=tuple(round(v * 0.4) for v in rim), width=max(1, more // 60))
    return out, page.width / out.width


# ---- all of it -----------------------------------------------------------------------------------------------------------
def carve(picture, kind, low, high, light=None, metal=True, blades=0):
    """-> [glb.Part] of the thing on a picture, upright from low to high in meters, held at the origin, and its outline is that of the picture. kind: one of KINDS. light: the color in which something on it
    shines, True for whatever shines there, or None. metal: whether it may be of metal, which mirrors a little. blades: how many flanges the head of a mace has"""
    mask = cut_out(picture, kind == "shield")
    ground = ground_of(picture)
    picture, mask = upright(picture, mask, kind)
    string = None
    if kind == "bow":
        picture, mask, middle, thin, string = strung(picture, mask)
    else:
        middle, thin = (mask.width / 2, mask.width / 8) if kind == "shield" else shaft_of(mask)
    picture, mask, middle = mirrored(picture, mask, middle, kind)
    each = across(mask)
    rows = [y for y, n in enumerate(each) if n]
    size, end, near = (high - low) / (rows[-1] - rows[0] + 1), rows[-1] + 1, CORNERS * (rows[-1] - rows[0])
    parts = parted(mask, kind, middle, thin)
    page, share = skin(*without_ground(picture.convert("RGB"), mask, ground)), 1.0
    shown = lights(page, mask, None if light is True else light) if light else None
    page = evened(page, mask, parts, ImageStat.Stat(shown.convert("RGB"), shown.getchannel("A").point(lambda v: 255 * (v > 128))).mean if shown else None)
    mirror = mirroring(page, mask, parts, shown) if metal else None
    if kind == "shield":
        page, share = plain_back(page, mask)
        if mirror:
            mirror, front = Image.new("L", (round(mirror.width / share), mirror.height), 255), mirror
            mirror.paste(front, (0, 0))
    behind = lambda x, y: (mask.width * (1 + (1 / share - 1) * (0.04 + 0.92 * x / mask.width)), y)
    spots, laid, faces = [], [], []
    for what, alone in parts:
        if made := built(what, alone, middle, thin, near, behind if kind == "shield" else None, blades):
            faces += [(a + len(spots), c + len(spots), b + len(spots)) for a, b, c in made[2]]  # rows go down and meters up, so what is seen from the front goes around the other way
            spots += made[0]
            laid += made[1]
    placed = [((x - middle) * size, -z * size, (end - y) * size + low) for x, y, z in spots]
    laid = [(x / mask.width * share, 1 - y / mask.height) for x, y in laid]
    out, normals, faces, was = shaded(placed, faces)
    look = page.convert("RGBA")
    if kind not in ("blade", "shield", "hammer", "bow") and (holes := gaps(picture, mask)):
        look.putalpha(ImageChops.invert(holes.resize(picture.size, Image.Resampling.BICUBIC)))
    if kind == "bow" and (rings := ImageChops.subtract(ImageChops.invert(flooded(ImageChops.invert(mask))), mask)).getbbox():
        look.putalpha(ImageChops.invert(rings.resize(picture.size, Image.Resampling.BICUBIC)))
    made = [glb.Part(glb.Material("painted", (1, 1, 1, 1), look, False), out, normals, [laid[n] for n in was], faces, "carved")]
    made[0].material.mirror = mirror
    if light and (shown := lights(page, mask, None if light is True else light)) and (lit := lifted(made[0], shown)):
        made.append(lit)
    if kind == "bow":
        color = ImageStat.Stat(picture.convert("RGB"), string.resize(picture.size, Image.Resampling.BICUBIC).point(lambda v: 255 * (v > 200))).mean if string else (205, 196, 172)
        made.append(thread(*(((x - middle) * size, 0.0, (end - y) * size + low) for x, y in nocks(mask, string)), STRING * (high - low), color))
    return made


def thread(one, other, half, color):
    """The string of a bow from one spot to another"""
    around = [(half, 0.0), (0.0, half), (-half, 0.0), (0.0, -half)]
    spots = [(x + a, y + b, z) for x, y, z in (one, other) for a, b in around]
    faces = [face for n in range(4) for face in ((n, 4 + n, 4 + (n + 1) % 4), (n, 4 + (n + 1) % 4, (n + 1) % 4))]
    return glb.Part(glb.Material("string", (*((v / 255) ** 2.2 for v in color), 1.0), None, False), spots, [glb.unit((a, b, 0.0)) for _ in (one, other) for a, b in around], [(0.5, 0.5)] * 8, faces, "string")
