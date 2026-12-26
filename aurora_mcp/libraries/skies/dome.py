"""Where each dot of the round picture of a sky lies, and the model that carries it. The picture looks straight up: its middle is the top of the sky, the horizon a circle near its rim. It is
stereographic, so what is round in the sky is round in the picture, and the horizon, where people look, gets twice as many dots as the top"""
import functools
import math

from PIL import Image

import modeltext
from shading import LINEAR, NEAREST, Field

BELOW = 6  # degrees under the horizon that the picture shows, too. What lies deeper has the color of its rim, and so have its corners
REACH = 0.985 / math.tan(math.radians((90 + BELOW) / 2))  # how far out the horizon lies, as a share of half the picture
FAR, AROUND = 450, 48  # meters to the dome, as far as that of the game's own skies, and its faces once around
RINGS = (-90, -60, -30, -BELOW, -3, 0, 3, 6, 10, 14, 19, 25, 32, 40, 50, 62, 76, 90)  # degrees up, where its corners are
CORNER = 0.03, 0.97  # a spot of the picture that has nothing but the color of the rim


def way(turn, up):
    """Degrees clockwise from north, and up -> (east, north, up)"""
    turn, up = math.radians(turn), math.radians(up)
    return math.sin(turn) * math.cos(up), math.cos(turn) * math.cos(up), math.sin(up)


class Dome:
    """east, north, up: pictures of numbers, together the way that one looks at each dot"""
    def __init__(self, size):
        self.size, self.half, self.round = size, size / 2, size / 2 * REACH  # round: dots from the middle to the horizon, and also dots for a radian there
        line = Image.new("F", (2, 1))
        line.putdata([-1 / REACH, 1 / REACH])
        x = line.resize((size, 1), LINEAR, box=(0.5, 0, 1.5, 1)).resize((size, size), NEAREST)
        x, y = Field(x), Field(x.transpose(Image.Transpose.ROTATE_90))
        near = 2.0 / (x * x + y * y + 1.0)
        self.east, self.north, self.up = x * near, y * near, near - 1.0
        self.pieces = functools.lru_cache(8)(self.cut)

    def at(self, there):
        """A way that one looks -> its dot"""
        east, north, up = there
        return self.half + self.round * east / (1 + up), self.half - self.round * north / (1 + up)

    def seen(self, x, y):
        """A dot -> the way that one looks there"""
        x, y = (x - self.half) / self.round, (self.half - y) / self.round
        near = 2 / (1 + x * x + y * y)
        return x * near, y * near, near - 1

    def scale(self, up):
        """Dots for a radian where one looks so far up (the sine of it)"""
        return self.round / (1 + up)

    def near(self, there):
        """How close each dot is to a way: the cosine of the angle between them"""
        return self.east * there[0] + self.north * there[1] + self.up * there[2]

    def glow(self, there, wide):
        """1 there and less around it, so many degrees wide"""
        return ((self.near(there) + 1.0) * 0.5) ** (2 / math.radians(wide) ** 2)

    def cut(self, low=-0.25, high=1.0, least=8):
        """[(its box, the ways that one looks at its four corners)]: the squares in which a picture is laid onto the sky between two heights (their sines). Near the horizon everything lies closer and
        closer together, so there they are smaller, down to so many dots"""
        out, seen = [], functools.lru_cache(None)(self.seen)

        def piece(x, y, cell):
            four = seen(x, y), seen(x, y + cell), seen(x + cell, y + cell), seen(x + cell, y)
            bottom, top = (how(one[2] for one in four) for how in (min, max))
            if top < low or bottom > high:
                return
            if cell > least and bottom < {64: 0.75, 32: 0.4}.get(cell, 0.13):
                for n in range(4):
                    piece(x + n % 2 * cell // 2, y + n // 2 * cell // 2, cell // 2)
            else:
                out.append(((x, y, x + cell, y + cell), four))
        for y in range(0, self.size, 64):
            for x in range(0, self.size, 64):
                piece(x, y, 64)
        return out

    def laid(self, source, rows, how=LINEAR, empty=0.0):
        """A picture laid onto the sky, as a picture of this one's size. rows: [(a box, its four spots in source as eight numbers)]"""
        return source.transform((self.size, self.size), Image.Transform.MESH, rows, how, fillcolor=empty)


def panorama(picture, turn, size=(960, 240), wide=150, low=-5.0):
    """What one sees who turns their head: so many degrees around, from the ground upwards"""
    half, round_, cell, each = picture.width / 2, picture.width / 2 * REACH, 16, wide / size[0]

    def at(x, y):
        east, north, up = way(turn + (x - size[0] / 2) * each, max(-BELOW, low + (size[1] - y) * each))
        return half + round_ * east / (1 + up), half - round_ * north / (1 + up)
    rows = [((x, y, x + cell, y + cell), [v for spot in (at(x, y), at(x, y + cell), at(x + cell, y + cell), at(x + cell, y)) for v in spot]) for y in range(0, size[1], cell) for x in range(0, size[0], cell)]
    return picture.transform(size, Image.Transform.MESH, rows, LINEAR)


def model(code, words, look):
    """The dome with the picture of the same name, as the text of a model. It says itself what it shows and where the best of it stands, see viewpoint.BEST: that goes with the hak, wherever it goes"""
    spots, laid, faces = [], [], []
    for up in RINGS:
        for n in range(AROUND + 1):
            east, north, high = way(n * 360 / AROUND, up)
            u, v = CORNER if up < -BELOW else (0.5 + REACH / 2 * east / (1 + high), 0.5 + REACH / 2 * north / (1 + high))
            spots.append((round(FAR * east, 3), round(FAR * north, 3), round(FAR * high, 3)))
            laid.append((round(u, 5), round(v, 5), 0))
    rim = len(spots)
    spots += spots[3 * (AROUND + 1):4 * (AROUND + 1)]  # the rim once more: below it all has one color
    laid += [(*CORNER, 0)] * (AROUND + 1)
    row = lambda ring, n: (rim if ring == "rim" else ring * (AROUND + 1)) + n
    for low, high in [(0, 1), (1, 2), (2, "rim"), *((n, n + 1) for n in range(3, len(RINGS) - 1))]:
        for n in range(AROUND):
            a, b, c, d = row(low, n), row(low, n + 1), row(high, n + 1), row(high, n)  # seen from within, so clockwise from outside
            faces += [face for face, empty in (((a, b, c), low == 0), ((a, c, d), high == len(RINGS) - 1)) if not empty]
    root, mesh = modeltext.Node("dummy", code, None), modeltext.Node("trimesh", f"{code}_dome", code)
    mesh.values |= {"position": [0.0, 0.0, 0.0], "diffuse": [1.0, 1.0, 1.0], "ambient": [1.0, 1.0, 1.0], "specular": [0.0, 0.0, 0.0], "shininess": [11], "shadow": [0], "render": [1], "bitmap": [code], "tilefade": [0], "rotatetexture": [0]}
    mesh.tables = {"verts": spots, "tverts": laid, "faces": [[*face, 1, *face, 1] for face in faces]}
    whole = modeltext.Model(code, "effect")
    whole.nodes += [root, mesh]
    return f"# A sky from words: {words}\n# best seen to {round(look) % 360} degrees\n".encode("ascii", "replace") + modeltext.write(whole)
