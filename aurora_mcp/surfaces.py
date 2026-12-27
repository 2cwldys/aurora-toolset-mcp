"""A picture becomes the surface of a tileset: painted, a photo, or one of the game's, it lies side by side with itself without a seam. Nothing gets blurred: where two pieces of the picture meet, the way between
them goes where they differ least, as a mason would lay them. On the ground it is turned with its tiles, too, so no edge of it may be darker than another. What has large shapes that catch the eye is laid out anew
over a whole tile, so that nobody sees them in rows. Pillow only. Engine."""
import random
from typing import NamedTuple

from PIL import Image, ImageChops, ImageFilter, ImageStat

T = Image.Transpose
FINE = 512               # the side of the picture in which the best way is looked for
SIZES = 256, 512, 1024   # sides of a finished surface
LAP = 0.16               # how much of it lies over itself where its edges are joined
SEEN = 0.5               # from here on somebody sees the seam, see seam(). The game's own that go on have 0.4 at most, and what is cut out of them 0.58 and more
APART = 10               # and from here on a line between two edges, see apart()
ROWS = 0.055             # and from here on which tiles are turned, see rows()
EVEN = 0.8               # how much of the light that falls on it from one side is taken away
SPOT = 1 / 15            # of its side: what is light or dark over more than about three times that is seen from afar as a pattern, again and again. 5 m of ground: spots of a meter
CALM = 2                 # shades of 255: how much such spots may differ. A plaza where one saw them from afar had 3, meadows of the game have 1.6 to 2.2
METERS = 5               # so much of a floor or a wall one picture covers, and one that was laid out anew covers a tile of 10
SHAPES = 12              # shades of 255: from here on shapes of half a meter to two are seen again and again, see shapes(). Floors of the game have 5 to 11, its lava 20
ORDER = 0.85             # and what is more like itself than that a bit further on has an order of its own, as a chess board: it stays as it is, see order()
OVER = 0.2               # how much of two pieces lies over each other where a picture is laid out anew
TRIES = 10               # so many places of the picture are tried for each piece
OWN = 9                  # shades of 255: spots that differ more are no spots, but what is drawn on it, as the squares of a chess board


class Surface(NamedTuple):
    picture: Image.Image
    said: list       # what was done, and what is still not right
    before: float    # its seam before, see seam()
    after: float
    whole: bool = False  # it was right already, and nothing at all was changed
    meters: int = METERS  # how much of the ground it covers, from side to side


# ---- how good is it? -------------------------------------------------------------------------------------------------
def step(one, other):
    return sum(ImageStat.Stat(ImageChops.difference(one, other)).mean) / 3


def around(page, times):
    for _ in range(times % 4):
        page = page.transpose(T.ROTATE_270)  # clockwise: the top becomes the right side
    return page


def seam(page):
    """How well it goes on beside itself: 0 as inside of it, 1 as if two strangers met there. A joint between stones that lies right at the edge is no seam, so what is near the edge counts, too"""
    page = page.convert("RGB")
    w, h = page.size
    near = (step(page.crop((0, 0, w - 1, h)), page.crop((1, 0, w, h))) + step(page.crop((0, 0, w, h - 1)), page.crop((0, 1, w, h)))) / 2
    far = (step(page, ImageChops.offset(page, w * 3 // 7, h // 3)) + step(page, ImageChops.offset(page, w // 3, h * 4 // 9))) / 2
    worst = 0
    for one in (page, page.transpose(T.ROTATE_90)):
        last = one.height - 1
        row = lambda y: one.crop((0, y, one.width, y + 1))
        worst = max(worst, step(row(last), row(0)) - max(near, *(step(row(y), row(y + 1)) for y in (0, 1, 2, last - 3, last - 2, last - 1))))
    return max(0.0, worst / max(far - near, far / 5, 1.0))  # of mere grain each dot is a stranger to the next


def apart(page):
    """How much its four edges differ in color as a whole, in shades of 255: a dark edge beside a bright one is seen as a line, also where the picture is too fine for anybody to see a seam"""
    means = [ImageStat.Stat(around(page, k).crop((0, 0, page.width, max(1, page.width // 6)))).mean for k in range(4)]
    return max(abs(a - b) for one in means for other in means for a, b in zip(one, other))


def rows(page):
    """How much more it changes from top to bottom than from side to side, or the other way round: bricks and planks lie in rows"""
    gray = page.convert("L").resize((256, 256), Image.Resampling.BOX)
    across, down = (ImageStat.Stat(ImageChops.difference(gray, ImageChops.offset(gray, *by))).mean[0] for by in ((5, 0), (0, 5)))
    return abs(down - across) / max(down + across, 1.0)


def woven(page):
    """Whether its own pattern goes on over its edges: what comes again further on, across and along, as the squares of a chess board do. They end right at the edge, and seam() can't tell that from a cut"""
    small = page.convert("L").resize((64, 64), Image.Resampling.BOX)
    off = lambda x, y: ImageStat.Stat(ImageChops.difference(small, ImageChops.offset(small, x, y))).mean[0]
    far = sum(off(x, y) for x, y in ((27, 21), (13, 38), (41, 9), (22, 50))) / 4
    return far > 1 and all(min(off(*((n, 0) if across else (0, n))) for n in range(8, 57)) < far / 5 for across in (True, False))


def fits(page, turns=False):
    """Whether nobody sees where it begins anew. On the ground, what is fine needn't go on after a quarter turn, as the grass and the stones of the game don't: it is enough that no edge is darker than another"""
    return (seam(page) < SEEN or woven(page)) and not (turns and apart(page) > APART)


def slope(page):
    """How much brighter one part of it is than another, in shades of 255, when all that is small is left out: light from one side, a dark corner"""
    low = page.convert("L").resize((4, 4), Image.Resampling.BOX).getextrema()
    return low[1] - low[0]


def shapes(page):
    """How much shapes of half a meter to two stand out from it, in shades of 255: the cracks of lava, a large pale stone. They are what the eye finds again and again"""
    fine, wide = (repeating(page, 128 * meters / METERS) for meters in (0.12, 0.5))
    return max(ImageStat.Stat(ImageChops.subtract(fine, wide, 1, 128)).stddev)


def order(page):
    """How little it looks like itself a bit further on: 0 for a chess board, 1 for what grew by chance"""
    small = page.convert("L").resize((64, 64), Image.Resampling.BOX)
    far = [ImageStat.Stat(ImageChops.difference(small, ImageChops.offset(small, x, y))).mean[0] for y in range(33) for x in range(-32, 32) if max(abs(x), y) >= 8]
    return min(far) * len(far) / max(sum(far), 1.0)


# ---- light and size ---------------------------------------------------------------------------------------------------
def evened(page, much=EVEN):
    """Without the light that falls on it from one side: what is brighter over a large part becomes as bright as the rest. A stone of another color stays"""
    return without(page, page.resize((32, 32), Image.Resampling.BOX).filter(ImageFilter.GaussianBlur(5)), much)


def repeating(page, blur):
    """It on 128 x 128 dots, blurred, and it still goes on at its sides"""
    small, wide = page.resize((128, 128), Image.Resampling.BOX), Image.new("RGB", (192, 192))
    for x in (-96, 32, 160):
        for y in (-96, 32, 160):
            wide.paste(small, (x, y))
    return wide.filter(ImageFilter.GaussianBlur(blur)).crop((32, 32, 160, 160))


def spots(page):
    """What is light and dark in it over a wide part, as a small picture that goes on at its sides"""
    return repeating(page, 128 * SPOT)


def calmed(page):
    """Without its wide light and dark spots. From above, a plaza of 40 m showed them as rows of dark diamonds. Stones and joints stay as sharp as they are"""
    wide = spots(page).convert("L")
    return without(page, wide.convert("RGB")) if ImageStat.Stat(wide).stddev[0] < OWN else page  # all three colors by the same: the dark crust of lava became blue in one place and brown in another


def without(page, wide, much=1.0):
    """The picture less a small one of what is wide in it, as bright as before"""
    wide, out = wide.resize(page.size, Image.Resampling.BICUBIC), []
    for band, low in zip(page.split(), wide.split()):
        mean = ImageStat.Stat(low).mean[0]
        same = ImageChops.subtract(band, low, 2, 128)  # (band - low) / 2 + 128, so that nothing is lost under black or over white on the way
        out.append(Image.blend(band, same.point([max(0, min(255, round((v - 128) * 2 + mean))) for v in range(256)]), much))
    return Image.merge("RGB", out)


def sized(page, side):
    """Another size, and it goes on at its sides as well as before"""
    (w, h), more = page.size, 32
    wide = Image.new("RGB", (w + 2 * more, h + 2 * more))
    for x in (more - w, more, more + w):
        for y in (more - h, more, more + h):
            wide.paste(page, (x, y))
    return wide.resize((side, side), Image.Resampling.LANCZOS, (more, more, more + w, more + h))


def side_for(page):
    """The side of the finished surface: no larger than the picture, for nothing can be won by that"""
    return next((side for side in reversed(SIZES) if side <= min(page.size) * 1.25), SIZES[0])


# ---- ways -------------------------------------------------------------------------------------------------------------
def costs(one, other):
    """What it costs to change from one picture to the other at each dot: how much they differ there"""
    return [v * v + 4 for v in ImageChops.difference(one, other).convert("L").filter(ImageFilter.BoxBlur(1)).tobytes()]


def way(table, wide, high, begins=None, ends=None):
    """The cheapest way from the first to the last row of a table of costs, one step to the side at most from row to row -> (what it costs, [column in each row])"""
    row = [table[x] if begins is None or x == begins else 1e12 for x in range(wide)]
    came = []
    for y in range(1, high):
        at, new, steps = y * wide, [0] * wide, bytearray(wide)
        for x in range(wide):
            best, step_ = row[x], 1
            if x and row[x - 1] < best:
                best, step_ = row[x - 1], 0
            if x < wide - 1 and row[x + 1] < best:
                best, step_ = row[x + 1], 2
            new[x], steps[x] = best + table[at + x], step_
        row = new
        came.append(steps)
    x = min(range(wide), key=row.__getitem__) if ends is None else ends
    cost, out = row[x], [x]
    for steps in reversed(came):
        x += steps[x] - 1
        out.append(x)
    return cost, out[::-1]


def drawn(size, white):
    """A mask. white(x, y) says where it lets through"""
    mask = Image.new("L", size)
    mask.putdata([255 if white(x, y) else 0 for y in range(size[1]) for x in range(size[0])])
    return mask


def larger(mask, size):
    return mask if mask.size == size else mask.resize(size, Image.Resampling.BICUBIC)


def squared(page):
    """Its middle, as a square"""
    w, h = page.size
    side = min(w, h)
    left, top = (w - side) // 2, (h - side) // 2
    return page.crop((left, top, left + side, top + side))


def goes_on(page):
    """Its right side goes on with its left one: what lies over itself there is cut along the best way, which ends as high as it begins"""
    w, h = page.size
    band, small = round(w * LAP), max(1, w // FINE)
    left, right = page.crop((0, 0, band, h)), page.crop((w - band, 0, w, h))
    a, b = (one.resize((band // small, h // small), Image.Resampling.BOX) for one in (left, right))
    table = costs(a, b)
    begins = way(table, *a.size)[1][a.size[1] // 2]
    cut = way(table, *a.size, begins, begins)[1]
    out = page.crop((0, 0, w - band, h))
    out.paste(Image.composite(left, right, larger(drawn(a.size, lambda x, y: x > cut[y]), left.size)), (0, 0))
    return out


def joined(page, side=None):
    """It goes on at all its sides. For the ground, a line of the picture along all four edges was tried, too, so that it goes on after a quarter turn: around stones one saw it as a frame, and nobody sees a stone
    that ends where another tile begins"""
    page = evened(squared(page.convert("RGB")))
    return sized(goes_on(goes_on(page.transpose(T.ROTATE_90)).transpose(T.ROTATE_270)), side or side_for(page))


# ---- over a whole tile ----------------------------------------------------------------------------------------------
def piece(page, how, at, side):
    """A square of it that is larger than itself, turned by so many quarters, from 4 on in a mirror"""
    page, out, n = around(page.transpose(T.FLIP_LEFT_RIGHT) if how > 3 else page, how), Image.new("RGB", (side, side)), page.width
    for x in range(-1, side // n + 1):
        for y in range(-1, side // n + 1):
            out.paste(page, (x * n + at[0], y * n + at[1]))
    return out


def ringed(one, other, lap, ring):
    """Two pictures side by side that lie over each other by so much, at both ends -> (how much they differ along the cuts, both as one picture whose sides go on). ring: its top goes on with its bottom, too"""
    n, high, cost = one.width - lap, one.height, 0
    out = Image.new("RGB", (2 * n, high))
    for x, (left, right) in enumerate(((other, one), (one, other))):
        a, b = left.crop((n, 0, n + lap, high)), right.crop((0, 0, lap, high))
        size = max(8, lap // 2), high // 2
        table = costs(*(each.resize(size, Image.Resampling.BOX) for each in (a, b)))
        much, cut = way(table, *size)
        if ring:
            much, cut = way(table, *size, cut[size[1] // 2], cut[size[1] // 2])
        out.paste(right.crop((0, 0, n, high)), (x * n, 0))
        out.paste(Image.composite(b, a, larger(drawn(size, lambda x, y: x > cut[y]), (lap, high))), (x * n, 0))
        cost += much
    return cost, out


def widened(page, seed=1):
    """It laid out anew over a square twice as wide: four pieces of it, each turned or in a mirror and from another place, joined where they differ least. What has a direction keeps it"""
    page = page if page.width <= FINE else sized(page, FINE)
    n, luck = page.width, random.Random(seed)
    lap = round(n * OVER)
    ways = luck.sample((2, 4, 6) if rows(page) > ROWS else range(1, 8), 3)
    some = lambda how: piece(page, how, (luck.randrange(n), luck.randrange(n)), n + lap)
    best = lambda tried: min(tried, key=lambda one: one[0])[1]
    first = piece(page, 0, (0, 0), n + lap)
    upper = best(ringed(first, some(ways[0]), lap, False) for _ in range(TRIES)).transpose(T.ROTATE_90)
    lower = best(ringed(some(ways[1]), some(ways[2]), lap, False) for _ in range(TRIES))
    return settled(best(ringed(upper, ImageChops.offset(lower, luck.randrange(2 * n), 0).transpose(T.ROTATE_90), lap, True) for _ in range(TRIES)).transpose(T.ROTATE_270))


def settled(page):
    """Moved within itself until its edges lie where the least is to be seen. Turned tiles meet there, and a bright crack that ends at a line catches the eye"""
    small = page.resize((FINE // 2, FINE // 2), Image.Resampling.BOX)
    far = Image.merge("RGB", [band.point([min(255, round((v - mean) ** 2 / 60)) for v in range(256)]) for band, mean in zip(small.split(), ImageStat.Stat(small).mean)])
    at = []
    for one in (far.transpose(T.ROTATE_270), far):  # its columns, and then its rows
        lines = [sum(ImageStat.Stat(one.crop((0, y, one.width, y + 1))).mean) for y in range(one.height)]
        at.append(min(range(one.height), key=lambda y: lines[y] + lines[y - 1]))
    return ImageChops.offset(page, *(-place * page.width // small.width for place in at))


# ---- all of it --------------------------------------------------------------------------------------------------------
def finished(page, turns, side=None, calm=False, meters=METERS):
    """A picture of anybody's as a surface -> Surface. One that is right already stays as it is. turns: it lies on the ground. calm: its wide spots are taken out, too, although it goes on, for it is nobody's yet.
    meters: so much of the ground it covers. None: 5, or 10 if it has large shapes that one would see every 5"""
    done = right(page.convert("RGB"), turns, side, calm)
    if not turns or (meters or METERS) > METERS or shapes(done.picture) <= SHAPES or order(done.picture) < ORDER:
        return done._replace(meters=meters or METERS)
    if meters:
        return done._replace(said=[*done.said, f"LOOK: it has large shapes that catch the eye, and one sees them again every {METERS} m"])
    out, was = widened(done.picture), looks_bad(done.picture, True)
    return done._replace(picture=out, whole=False, meters=2 * METERS, after=seam(out), said=[
        *(line for line in done.said if line not in was), *(line for line in looks_bad(out, True) if "in rows" not in line), f"it has large shapes, so it was laid out anew over {2 * METERS} m, in pieces that are turned and mirrored, and nobody sees them every {METERS} m"])


def right(page, turns, side, calm):
    """What finished() does before it asks for large shapes"""
    before, light, good, goes = seam(page), slope(page), fits(page, turns), page.width == page.height and (seam(page) < SEEN or woven(page))
    calm = turns and (not good or calm and ImageStat.Stat(spots(page).convert("L")).stddev[0] > CALM)
    if goes and not calm and page.width in SIZES:
        return Surface(page, looks_bad(page, turns), before, before, True)
    out = (page if page.width in SIZES and not side else sized(page, side or side_for(page))) if goes else joined(page, side)
    said = ["its edges were joined"] if not goes else [f"made {out.width} x {out.height}, for it goes on already"] if out.size != page.size else []
    if calm:
        out, was = calmed(out), out
        said += ["wide dark spots were taken out of it"] if goes and out is not was else []
    if not goes and light - slope(out) > 12:
        said.append("light from one side was taken out of it")
    if max(page.size) > 1.2 * min(page.size):
        said.append("only its middle was taken, for it has to be a square")
    if min(page.size) < 256:
        said.append(f"LOOK: it has only {page.width} x {page.height} dots, so it will look blurred")
    return Surface(out, said + looks_bad(out, turns), before, seam(out))


def looks_bad(page, turns):
    """What somebody still sees of a finished one, in words"""
    out = ["LOOK: one still sees where it begins anew"] if seam(page) >= SEEN and not woven(page) else []
    if turns and apart(page) > APART:
        out.append("LOOK: it is darker at one edge than at another, and the ground turns with its tiles, so one sees lines between them. Take a picture that is the same all over")
    if turns and rows(page) > ROWS:
        out.append("LOOK: what is on it lies in rows, so one sees which tiles are turned. For the ground take one without a direction")
    return out


def shown(page, turns, many=3, side=256, seed=3, meters=METERS):
    """How it looks side by side with itself, a floor turned as it comes. One that covers more is shown fewer times, and as large as it lies there"""
    if meters > METERS:
        whole = shown(page, turns, -(-many * METERS // meters), side * meters // METERS, seed)
        return whole.crop((0, 0, side * many, side * many))
    luck, out, small = random.Random(seed), Image.new("RGB", (side * many, side * many)), page.convert("RGB").resize((side, side), Image.Resampling.LANCZOS)
    for x in range(many):
        for y in range(many):
            out.paste(around(small, luck.randrange(4)) if turns else small, (x * side, y * side))
    return out
