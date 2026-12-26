"""Pictures in relief: draws raised and sunken shapes, works out light, shadow and worn edges from their height, and says for every dot which of the wearer's colors it takes (.plt).
It knows how to draw, not what: all shapes, sizes and textures are told to it. Places are parts of the picture (u around from left to right, v up), sizes are meters on the finished thing."""
import functools
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import modelbox

DYE = {name: n for n, name in enumerate(modelbox.DYES)}
FINE = 2  # drawn so many times larger


@functools.lru_cache(maxsize=64)
def noise(size, seed, cells, stretch=1.0):
    """Soft clouds from 0 to 255 that go on at the left and right edge. cells: so many across; stretch: longer upwards"""
    chance, (w, h) = random.Random(repr((seed, cells))), size
    across, up = max(2, cells), max(2, round(cells * h / w / stretch))
    small = Image.new("L", (across + 4, up + 4))
    for y in range(up + 4):
        row = [chance.randrange(256) for _ in range(across)]
        for x in range(across + 4):
            small.putpixel((x, y), row[(x - 2) % across])
    return small.resize((round(w * (across + 4) / across), round(h * (up + 4) / up)), Image.Resampling.BICUBIC).crop(
        ((x := round(w * 2 / across)), (y := round(h * 2 / up)), x + w, y + h))


def shifted(picture, right, down):
    """Goes on at the left and right edge, but not at the top and the bottom"""
    out = ImageChops.offset(picture, right, 0)
    if down:
        w, h = picture.size
        edge = out.crop((0, 0, w, 1) if down > 0 else (0, h - 1, w, h)).resize((w, abs(down)))
        moved = Image.new(picture.mode, (w, h))
        moved.paste(out, (0, down))
        moved.paste(edge, (0, 0 if down > 0 else h + down))
        out = moved
    return out


def soft(picture, dots):
    """Blurred, and it goes on at the left and right edge"""
    if dots < 0.3 or not (there := picture.getbbox()):
        return picture
    side, (w, h), far = min(picture.width, math.ceil(dots * 3)), picture.size, math.ceil(dots * 3) + 3  # nothing gets further than that
    left, top, right, low = there[0] - far, max(0, there[1] - far), there[2] + far, min(h, there[3] + far)
    if left >= 0 and right <= w and (right - left) * (low - top) < 0.6 * w * h:  # a rivet on a large page: only around it something changes
        out = Image.new(picture.mode, picture.size)
        out.paste(picture.crop((left, top, right, low)).filter(ImageFilter.GaussianBlur(dots)), (left, top))
        return out
    page = Image.new(picture.mode, (w + 2 * side, h))
    for x in (side - w, side + w, side):
        page.paste(picture, (x, 0))
    return page.filter(ImageFilter.GaussianBlur(dots)).crop((side, 0, side + w, h))


class Relief:
    def __init__(self, wide, high, real, dye="metal1", tone=125, gloss=1.0, seed=1):
        """wide, high: dots; real: meters around and up; tone: how light; gloss: 1 is polished metal, 0 is dull cloth"""
        self.wide, self.high, self.real, self.seed = wide, high, (max(real[0], 1e-3), max(real[1], 1e-3)), seed
        self.size = wide * FINE, high * FINE
        self.per = self.size[0] / self.real[0], self.size[1] / self.real[1]  # dots for each meter
        self.height, self.tones = Image.new("L", self.size, 90), Image.new("L", self.size, tone)
        self.dyes, self.shines = Image.new("L", self.size, DYE[dye]), Image.new("L", self.size, round(gloss * 255))
        self.lit = None

    # ---- where: masks -------------------------------------------------------------------------------------------------
    def dots(self, spot):
        return spot[0] * self.size[0], (1 - spot[1]) * self.size[1]

    def drawn(self, draw):
        """draw(pen, change): change turns (u, v) into dots. What goes over the left or right edge comes in on the other side"""
        page = Image.new("L", self.size)
        pen = ImageDraw.Draw(page)
        for turn in (-1, 0, 1):
            draw(pen, lambda p: self.dots((p[0] + turn, p[1])))
        return page

    def area(self, *shapes):
        """polygons of (u, v)"""
        return self.drawn(lambda pen, at: [pen.polygon([at(p) for p in shape], fill=255) for shape in shapes])

    def line(self, points, wide, closed=False):
        """A band along points, wide in meters; wide may be a function of the part of the length, or a pair (at the start, at the end)"""
        points = [*points, points[0]] if closed else list(points)
        many = max(1, len(points) - 1)
        broad = wide if callable(wide) else (lambda t: wide[0] + (wide[1] - wide[0]) * t) if isinstance(wide, tuple) else lambda t: wide

        def draw(pen, at):
            (px, py), dotted = self.per, [at(p) for p in points]
            for n, (a, b) in enumerate(zip(dotted, dotted[1:])):
                dx, dy = (b[0] - a[0]) / px, (b[1] - a[1]) / py
                long = math.hypot(dx, dy) or 1e-9
                r, s = broad(n / many) / 2, broad((n + 1) / many) / 2
                x, y = -dy / long * px, dx / long * py
                pen.polygon([(a[0] + x * r, a[1] + y * r), (b[0] + x * s, b[1] + y * s), (b[0] - x * s, b[1] - y * s), (a[0] - x * r, a[1] - y * r)], fill=255)
                for (cx, cy), q in ((a, r), (b, s)):
                    pen.ellipse((cx - q * px, cy - q * py, cx + q * px, cy + q * py), fill=255)
        return self.drawn(draw)

    def rounds(self, spots, radius, flat=1.0):
        """Round dots; flat: how high they are for their width"""
        x, y = radius * self.per[0], radius * self.per[1] * flat
        return self.drawn(lambda pen, at: [pen.ellipse(((p := at(s))[0] - x, p[1] - y, p[0] + x, p[1] + y), fill=255) for s in spots])

    def band(self, low, high, wave=None):
        """All around, from v low to high; each may be a function of u"""
        f, g = (q if callable(q) else (lambda u, q=q: q) for q in (low, high))
        steps = [n / 48 for n in range(49)]
        return self.area([(u, f(u)) for u in steps] + [(u, g(u)) for u in reversed(steps)])

    def tiled(self, tile, wide, mask=None):
        """A texture: a gray picture of so many meters repeated all over, a whole number of times around"""
        many = max(1, round(self.real[0] / wide))
        w = self.size[0] / many
        h = max(2, round(w / self.per[0] * self.per[1] * tile.height / tile.width))
        page = Image.new("L", self.size)
        for n in range(many):
            x = round(n * w)
            piece = tile.resize((max(1, round((n + 1) * w) - x), h), Image.Resampling.LANCZOS)
            for y in range(self.size[1] - h, -h, -h):
                page.paste(piece, (x, y))
        return page

    # ---- what: height, color, light -------------------------------------------------------------------------------------
    def put(self, mask, dye=None, high=40, bevel=0.003, tone=None, gloss=None, shadow=0.5, over=0.012):
        """Raises (or with high under 0 sinks) what the mask shows. bevel: how wide its edge is; shadow: how dark it is beside it, over: how far"""
        inside = soft(mask, bevel * self.per[0]) if bevel else mask
        if bevel and high > 0:
            inside = ImageChops.multiply(inside, mask).point([round(255 * (max(0, v - 118) / 137) ** 0.75) for v in range(256)]) if bevel * self.per[0] > 1.2 else inside
        lift = inside.point([round(v * abs(high) / 255) for v in range(256)])
        self.height = (ImageChops.add if high > 0 else ImageChops.subtract)(self.height, lift)
        if shadow:
            dark = ImageChops.subtract(shifted(soft(mask, over * self.per[0] * 0.6), 0, round(over * self.per[1] * 0.45)), mask)
            self.tones = ImageChops.subtract(self.tones, dark.point([round(v * 0.3 * shadow) for v in range(256)]))
        if tone is not None:
            self.tones.paste(tone, mask=mask)
        if dye:
            self.dyes.paste(DYE[dye], mask=mask.point(lambda v: 255 if v > 127 else 0))
        if gloss is not None:
            self.shines.paste(round(gloss * 255), mask=mask)
        return self

    def bumps(self, texture, much=40, mask=None, darker=0.0):
        """A texture (gray, 0 low) on the height, and what is low in it is darker"""
        lift = texture.point([round(v * much / 255) for v in range(256)])
        higher = ImageChops.add(self.height, lift, 1, -round(much / 2))
        self.height = Image.composite(higher, self.height, mask) if mask else higher
        if darker:
            deep = texture.point([round((255 - v) * darker) for v in range(256)])
            tones = ImageChops.subtract(self.tones, deep)
            self.tones = Image.composite(tones, self.tones, mask) if mask else tones
        return self

    def shade(self, mask, much):
        """Lighter or darker, softly as the mask is"""
        change = mask.point([round(v * abs(much) / 255) for v in range(256)])
        self.tones = (ImageChops.add if much > 0 else ImageChops.subtract)(self.tones, change)
        return self

    def clouds(self, cells, much, seed=0, stretch=1.0, mask=None):
        """Uneven light"""
        n = noise(self.size, self.seed * 31 + seed, cells, stretch).point([round(v * 2 * much / 255) for v in range(256)])
        tones = ImageChops.add(self.tones, n, 1, -round(much))
        self.tones = Image.composite(tones, self.tones, mask) if mask else tones
        return self

    def taken(self, light, numbers, spot=(0, 0)):
        """A finished picture instead: light and dyes as they are"""
        self.lit = light.resize((self.wide, self.high)), numbers.resize((self.wide, self.high), Image.Resampling.NEAREST)
        return self

    def finished(self, relief=1.0):
        """-> (light, the numbers of the dyes), both gray pictures"""
        if self.lit:
            return self.lit
        step = max(1, round(self.per[0] * 0.0012))
        h = self.height
        slope = ImageChops.subtract(shifted(h, 0, -step), shifted(h, 0, step), 1, 128)  # light comes from above
        aside = ImageChops.subtract(shifted(h, -step, 0), shifted(h, step, 0), 1, 128)
        edge = ImageChops.subtract(h, soft(h, self.per[0] * 0.0045), 1, 128)  # what stands out is worn, what is deep is dirty
        dull = lambda k: [round(min(255, max(0, 128 + (v - 128) * k * relief))) for v in range(256)]
        light = self.tones
        for part, metal, cloth in ((slope, 1.9, 1.15), (aside, 0.8, 0.5), (edge, 1.7, 0.95)):
            light = Image.composite(ImageChops.add(light, part.point(dull(metal)), 1, -128), ImageChops.add(light, part.point(dull(cloth)), 1, -128), self.shines)
        streaks = noise(self.size, self.seed + 5, 26, 7.0).point([round(v * 26 / 255) for v in range(256)])
        grain = noise(self.size, self.seed + 9, max(24, self.wide // 3)).point([round(v * 14 / 255) for v in range(256)])
        light = Image.composite(ImageChops.add(light, streaks, 1, -13), light, self.shines)
        light = ImageChops.add(light, grain, 1, -7).point([min(250, max(8, v)) for v in range(256)])
        return light.resize((self.wide, self.high), Image.Resampling.BOX), self.dyes.resize((self.wide, self.high), Image.Resampling.NEAREST)
