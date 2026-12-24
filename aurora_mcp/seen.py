"""What the agent has seen already. A picture of the whole toolset costs as much as two pages of text, so after an action it only gets what is new: the window
that opened, the parts that changed, or nothing if nothing did. If a window closes, what is behind it is compared with how it looked before. In the area's own view
water ripples and torches flicker, so there only more than that counts, and if much of it changed a smaller picture says enough."""
from PIL import Image, ImageChops

CELL, GROUP, EDGE = 8, 4, 8  # pixels of a cell; cells of a group: what is in groups beside each other belongs together; pixels around a part
MOST, PARTS, AGAIN = 0.5, 4, 40  # from half of the window on it is all of it; so many parts at most; after so many answers all of it again
SPARE, LEAST = 20_000, (160, 48)  # so many pixels more are worth it to see two parts together; a part is at least so wide and high, or nobody knows what it is
STILL, RIPPLE, SMALL = 3, 16, 640  # how much brighter or darker a cell must be to count, and in the area's view; pixels across of a view that is only for an overview


def boxes(changed, least=STILL):
    """[(left, top, right, bottom)] of what is different, in pixels: things that are close to each other are one. changed: the difference of two pictures, in grey"""
    marks = changed.reduce(CELL).point(lambda v: 255 if v > least else 0)
    groups, found = marks.reduce(GROUP), []
    left = {(n % groups.width, n // groups.width) for n, mark in enumerate(groups.tobytes()) if mark}
    while left:
        near, more = [], [left.pop()]
        while more:
            x, y = more.pop()
            near.append((x, y))
            close = {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & left
            left -= close
            more += close
        x0, y0, x1, y1 = (GROUP * n for n in (min(x for x, _ in near), min(y for _, y in near), max(x for x, _ in near) + 1, max(y for _, y in near) + 1))
        x2, y2, x3, y3 = marks.crop((x0, y0, min(x1, marks.width), min(y1, marks.height))).getbbox()
        found.append((x0 + x2, y0 + y2, x0 + x3, y0 + y3))
    size = lambda box: (box[2] - box[0]) * (box[3] - box[1])
    joined = lambda a, b: (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
    pairs = lambda: [(a, b) for n, a in enumerate(found) for b in found[n + 1:]]
    while len(found) > PARTS or any(size(joined(a, b)) <= size(a) + size(b) + SPARE / CELL ** 2 for a, b in pairs()):
        a, b = min(pairs(), key=lambda two: size(joined(*two)) - size(two[0]) - size(two[1]))
        found = [box for box in found if box not in (a, b)] + [joined(a, b)]
    def side(low, high, least, end):
        more = max(EDGE, (least - (high - low) * CELL) // 2)
        return max(0, low * CELL - more), min(end, high * CELL + more)
    sides = [(*side(x0, x1, LEAST[0], changed.width), *side(y0, y1, LEAST[1], changed.height)) for x0, y0, x1, y1 in found]
    return sorted((left, top, right, bottom) for left, right, top, bottom in sides)


class Eyes:
    """What one agent knows of the toolset"""
    def __init__(self):
        self.known, self.last, self.since = {}, None, 0  # the last picture for each set of open windows; which windows and which picture came last

    def all(self, image, windows=()):
        """It gets the whole picture"""
        self.last = {number for number, _ in windows}, image.convert("RGB")
        self.known, self.since = {**self.known, frozenset(self.last[0]): self.last[1]}, 0
        return image

    def news(self, image, windows=(), view=None, near=False):
        """windows: [(number, box)], front to back. view: the box of the open area, near: it matters, so not smaller. -> ([(picture, its place or None for all
        of it)], the words that go with them)"""
        image, open_now = image.convert("RGB"), {number for number, _ in windows}
        if self.last is None or self.last[1].size != image.size or self.since >= AGAIN:
            self.known = {}
            return [(self.all(image, windows), None)], ""
        before, new = self.known.get(frozenset(open_now)), open_now - self.last[0]
        clip = lambda box: (max(0, box[0]), max(0, box[1]), min(image.width, box[2]), min(image.height, box[3]))
        size = lambda box: max(0, box[2] - box[0]) * max(0, box[3] - box[1])
        small = None
        if new and before is None:
            parts, words = [clip(box) for number, box in windows if number in new], "the window that opened"
        else:
            changed, words = ImageChops.difference(before or self.last[1], image).convert("L"), "only what changed"
            if view and size(view := clip(view)):
                rest = changed.copy()
                rest.paste(0, view)
                for box in (clip(box) for _, box in windows[:-1]):  # what lies on it is part of a window again
                    rest.paste(changed.crop(box), box[:2])
                parts = boxes(rest)
                if len(windows) < 2:  # with a window in front of it nobody works there
                    there = [(view[0] + x0, view[1] + y0, view[0] + x1, view[1] + y1) for x0, y0, x1, y1 in boxes(changed.crop(view), RIPPLE)]
                    if len(there) > 2 or sum(map(size, there)) > size(view) / 3:
                        there = [view]
                        small = None if near or view[2] - view[0] <= SMALL else view
                    parts += there
            else:
                parts = boxes(changed)
        parts = [box for box in parts if size(box)]
        scale = SMALL / (small[2] - small[0]) if small else 1
        if sum(size(box) * (scale ** 2 if box == small else 0 if near and box == view else 1) for box in parts) > MOST * image.width * image.height:
            return [(self.all(image, windows), None)], ""
        self.last, self.since = (open_now, image), self.since + 1
        self.known[frozenset(open_now)] = image
        if not parts:
            return [], "Picture: nothing changed since the last one."
        where = "; ".join(f"{x0}, {y0} to {x1}, {y1}" + (f" (the area, at {scale:.0%} of its size)" if (x0, y0, x1, y1) == small else "") for x0, y0, x1, y1 in parts)
        cut = lambda box: image.crop(box).resize((SMALL, round((box[3] - box[1]) * scale)), Image.Resampling.LANCZOS) if box == small else image.crop(box)
        return [(cut(box), box) for box in parts], f"Picture: {words}, at x, y {where} of the whole. look shows all."
