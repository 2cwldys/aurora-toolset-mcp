"""Where a road or a plaza ends: the border wanders, single stones stick out, earth lies around them, and the ground creeps in.

The game's own sets do it with see-through pictures too: the grass lies under everything, and the road over it, 1 cm higher.
Here only the last bit is see-through, a strip as wide as HALF to each side of the border. All pictures are cut from the ground's
own one, at the very place where it lies in the tile, so the stones of a strip go on in the road. Plain numpy, no Blender.
"""
import numpy as np

REPEAT = 5.0        # metres per texture repeat, as TEX_REPEAT, unless a picture covers more
TILE = 10.0         # a strip is as long as a tile, so that its bends need not come again after 5 m
HALF = TILE / 8     # and reaches so far to each side: 4 of them fill one square picture, dot for dot as large as the ground
DOTS = 512          # per repeat at most: a strip of a larger ground would be a picture of 2048
ROUND = 1.2         # metres before a corner the border begins to turn
BENDS = 0.3         # metres: how far the border strays in long bends
FRAYS = 0.04        # metres: and in small ones. More of it, and stones stick out in groups, like teeth
LUCK = 0.2          # metres: how much sooner or later than its neighbour a stone goes
STONES = 0.3        # metres: how much further a stone reaches than the joint beside it
SHARP = 0.022       # metres: from there to not there
WORN = 0.028        # metres: how round the corners of a stone are
EARTH = 0.16        # metres of bare earth outside the border
CALM = 0.35         # metres: near the end of a tile nothing strays, for its neighbour may be turned
SETTLED = 1.6       # metres: and there the long bends begin and end


def smooth(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def blurred(page, dots):
    """Round the edges too, for the picture repeats."""
    n, m = page.shape
    fy, fx = np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(m)[None, :]
    return np.fft.irfft2(np.fft.rfft2(page) * np.exp(-2 * (np.pi * dots) ** 2 * (fx * fx + fy * fy)), s=(n, m))


def raised(picture, n):
    """0 to 1: joints are darker than what lies between them. Compared with what is around, so a dark corner doesn't count. n: dots per REPEAT"""
    light = picture[..., :3].mean(axis=2)
    fine = blurred(light, n * 0.006) - blurred(light, n * 0.07)
    return 0.5 + 0.5 * np.tanh(fine / (fine.std() + 1e-6))


def stones(high, n):
    """For each dot, how far it is to the middle of its stone, down and across: it climbs until it can't get any higher.

    What has no stones, as sand, falls into lumps of about a hand's breadth."""
    many = len(high)
    hill = blurred(high, n * 0.011)
    rows, cols = np.indices((many, many))
    best, to = hill, rows * many + cols
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near = np.roll(hill, (-dy, -dx), (0, 1))
            to = np.where(near > best, (rows + dy) % many * many + (cols + dx) % many, to)
            best = np.maximum(near, best)
    to = to.ravel()
    for _ in range(12):
        to = to[to]
    away = lambda middle, own: (middle.reshape(many, many) - own + many // 2) % many - many // 2
    return away(to // many, rows), away(to % many, cols)


def bends(n, metres, wide, seed):
    """-1 to 1 over a square of so many metres, with bends as wide as this. It repeats."""
    out = blurred(np.random.default_rng(seed).standard_normal((n, n)), n * wide / metres / 4)
    return np.tanh(out / out.std() / 0.8)


def corner(x, y, around):
    """How deep a place lies inside a corner that is round, in metres."""
    qx, qy = np.maximum(around - x, 0), np.maximum(around - y, 0)
    return np.where((qx > 0) & (qy > 0), around - (qx ** 1.5 + qy ** 1.5) ** (2 / 3), np.minimum(x, y))     # a little flatter than a circle


class Edge:
    """All pieces of the border of one ground. side: where its border runs, in metres from the middle of the tile."""

    def __init__(self, picture, side, seed, under=None, metres=REPEAT):
        """picture: rows from the bottom, 0 to 1. under: the mean color of what lies around it. metres: how much of the ground it covers"""
        picture = picture[..., :3]
        while len(picture) > DOTS * metres / REPEAT:
            picture = (picture[::2, ::2] + picture[1::2, ::2] + picture[::2, 1::2] + picture[1::2, 1::2]) / 4
        self.picture, self.side, self.many = picture, side, len(picture)
        self.n = round(self.many * REPEAT / metres)
        self.first = self.many // 2 if metres > REPEAT else 0       # its dot in the middle of the tile
        self.raised = raised(picture, self.n)
        self.middle = stones(self.raised, self.n)
        narrow = min(1.0, side / 2)     # a path of a metre can't stray as a road does
        self.round = ROUND * narrow
        n = 2 * self.n
        self.long, self.small = BENDS * narrow * bends(n, TILE, 4.2, seed), FRAYS * narrow * bends(n, TILE, 0.7, seed + 1)
        self.grain = bends(n, TILE, 0.09, seed + 2)
        self.luck = np.random.default_rng(seed + 3).uniform(-LUCK, LUCK, (self.many, self.many))
        light = picture.mean(axis=2)
        fine = light - blurred(light, 0.05 * self.n / REPEAT)
        self.fine = np.tanh(fine / fine.std() / 1.5)        # the earth is as rough as the ground
        own = picture.reshape(-1, 3).mean(axis=0)
        self.earth = 0.36 * (own + (own if under is None else np.asarray(under)[:3]))

    def strays(self, x, y):
        """How much further out the border runs at these places of the tile, in metres."""
        n = 2 * self.n
        end = np.minimum(np.abs(x % TILE - TILE / 2), np.abs(y % TILE - TILE / 2))      # metres to the end of the tile
        row, col = (np.floor((at / TILE + 0.5) * n).astype(int) % n for at in (y, x))
        return smooth(0, SETTLED, end) * self.long[row, col] + smooth(0.02, CALM, end) * self.small[row, col]

    def drawn(self, x0, y0, wide, high, deep):
        """The piece of so many dots whose lower left end is there. deep(x, y): metres inside the border, below 0 is outside."""
        n, many, dot = self.n, self.many, REPEAT / self.n
        more = n // 16      # drawn a little larger, for what throws a shadow may lie outside
        x, y = np.meshgrid(x0 + (np.arange(-more, wide + more) + 0.5) * dot, y0 + (np.arange(-more, high + more) + 0.5) * dot)
        row, col = ((np.floor(at / dot).astype(int) + self.first) % many for at in (y, x))
        inside = deep(x, y)
        down, across = (away[row, col] for away in self.middle)
        there = x + across * dot, y + down * dot
        stone = deep(*there) + self.strays(*there) + self.luck[(row + down) % many, (col + across) % many]    # a stone is there as a whole, or not at all
        end = np.minimum(TILE / 2 - np.abs(x), TILE / 2 - np.abs(y))
        line = inside + self.strays(x, y)
        border = np.where(end < CALM, line, 2.5 * stone) + STONES * smooth(0.02, CALM, end) * (self.raised[row, col] - 0.5)
        safe = HALF - 6 * dot
        border = np.where(inside > safe, 1.0, np.where(inside < -safe, -1.0, border))
        there = smooth(-SHARP, SHARP, border)
        there = np.where(np.abs(inside) > safe, there, smooth(0.32, 0.68, blurred(there, WORN / dot)))

        close, wider = (np.clip(blurred(there, metres / dot), 0, 1) for metres in (0.022, 0.08))
        big = np.floor((np.stack([y, x]) / TILE + 0.5) * 2 * n).astype(int) % (2 * n)
        grain = self.grain[big[0], big[1]]
        bare = np.maximum(smooth(-EARTH - 0.1, -EARTH + 0.1, line + 0.13 * grain), smooth(0.04, 0.3, wider + 0.09 * grain))
        shade = smooth(0.05, 0.6, close)
        below = np.maximum(0.93 * bare, 0.6 * shade) * (1 - there) * smooth(-safe, 0.2 - safe, inside)
        ground = self.earth * ((1 + 0.16 * grain + 0.4 * self.fine[row, col]) * (1 - 0.65 * shade))[..., None]
        alpha = there + below
        mixed = (there[..., None] * self.picture[row, col] + below[..., None] * ground) / np.maximum(alpha, 1e-4)[..., None]
        mixed = np.where(alpha[..., None] > 0.004, mixed, self.earth)
        return np.clip(np.dstack([mixed, alpha]), 0, 1)[more:-more, more:-more]

    def strips(self):
        """Four strips, one above the other: ground above a border, below one, right of one, left of one."""
        k, side = self.n // 2, self.side
        flat = [self.drawn(-TILE / 2, sign * side - HALF, 4 * k, k, lambda x, y: -sign * (y - sign * side)) for sign in (-1, 1)]
        tall = [self.drawn(sign * side - HALF, -TILE / 2, k, 4 * k, lambda x, y: -sign * (x - sign * side)).swapaxes(0, 1) for sign in (-1, 1)]
        return np.concatenate(flat + tall)

    def corners(self):
        """Eight corners in two rows: the ground in one quarter only, and then everywhere but in one. They lie so that neighbours fit."""
        k, side = self.n // 2, self.side
        def one(sx, sy, way):   # way 1: it lies in the quarter towards the middle of the tile, -1: everywhere but in the one away from it
            return self.drawn(sx * side - HALF, sy * side - HALF, k, k, lambda x, y: way * corner(-way * sx * (x - sx * side), -way * sy * (y - sy * side), self.round))
        return np.concatenate([np.concatenate([one(-1, sy, 1), one(1, sy, 1), one(1, sy, -1), one(-1, sy, -1)], axis=1) for sy in (-1, 1)])
