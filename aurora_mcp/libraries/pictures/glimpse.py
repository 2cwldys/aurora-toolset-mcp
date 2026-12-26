"""What a picture shows, in words and numbers: how tall it is for its width, how its outline runs from top to bottom, and its colors from top to bottom. An agent that sees pictures can compare
its model with that, and a local model that sees none can model after it all the same"""
from gamepictures import color_words
from PIL import Image, ImageChops, ImageFilter

GRID = 96       # the picture is looked at so finely
APART = 26      # so far a point is from the color of the ground to belong to the thing
BANDS = "top", "upper part", "middle", "lower part", "bottom"


def ground_of(small):
    """The color all around the thing: the middle one of the edge"""
    wide, high = small.size
    edge = [small.getpixel((x, y)) for x in range(wide) for y in (0, high - 1)] + [small.getpixel((x, y)) for y in range(high) for x in (0, wide - 1)]
    return tuple(sorted(point[n] for point in edge)[len(edge) // 2] for n in range(3))


def outline(picture):
    """(rows of true and false: what belongs to the thing, the small picture), or None if it has no plain ground around it"""
    small = picture.convert("RGB").resize((GRID, GRID), Image.Resampling.BOX)
    apart = ImageChops.difference(small, Image.new("RGB", small.size, ground_of(small)))
    most = ImageChops.lighter(ImageChops.lighter(*apart.split()[:2]), apart.split()[2]).filter(ImageFilter.MedianFilter(3))
    rows = [[most.getpixel((x, y)) > APART for x in range(GRID)] for y in range(GRID)]
    edge = [*rows[0], *rows[-1], *(row[0] for row in rows), *(row[-1] for row in rows)]
    share = sum(map(sum, rows)) / GRID ** 2
    return (rows, small) if sum(edge) < len(edge) * 0.2 and 0.01 < share < 0.9 else None


def main_colors(points, most=3):
    """What people call the colors that are seen most -> ["dark gray", "brown"]"""
    count = {}
    for point in points:
        count[name] = count.get(name := color_words(point), 0) + 1
    whole = sum(count.values()) or 1
    return [name for name, many in sorted(count.items(), key=lambda one: -one[1])[:most] if many > whole * 0.1]


def seen(picture):
    """-> [sentences]"""
    wide, high = picture.size
    found = outline(picture)
    if not found:
        small = picture.convert("RGB").resize((GRID, GRID), Image.Resampling.BOX)
        thirds = [main_colors([small.getpixel((x, y)) for y in range(n * GRID // 3, (n + 1) * GRID // 3) for x in range(GRID)], 2) for n in range(3)]
        return ["Colors: " + "; ".join(f"{part} {', '.join(names)}" for part, names in zip(("above", "in the middle", "below"), thirds) if names)]
    rows, small = found
    there = [y for y, row in enumerate(rows) if any(row)]
    left, right = min(row.index(True) for row in rows if any(row)), max(GRID - 1 - row[::-1].index(True) for row in rows if any(row))
    top, bottom = there[0], there[-1]
    across, up = (right - left + 1) * wide / GRID, (bottom - top + 1) * high / GRID
    ratio = up / across
    out = [f"It is {ratio:.1f} times as high as wide" if ratio >= 1.15 else f"It is {1 / ratio:.1f} times as wide as high" if ratio <= 0.87 else "It is about as high as wide"]
    lying = ratio < 0.6  # a sword on its side: from its left end to its right one says more
    lines = [[row[x] for row in rows] for x in range(left, right + 1)] if lying else rows[top:bottom + 1]
    each = [sum(line) for line in lines]
    parts = [each[n * len(each) // 5:max((n + 1) * len(each) // 5, n * len(each) // 5 + 1)] for n in range(5)]
    widest = max(each) or 1
    names = ("left end", "left of the middle", "middle", "right of the middle", "right end") if lying else BANDS
    out.append(("How thick it is, " if lying else "How wide it is, ") + "in parts of a hundred of its widest place: " + ", ".join(f"{name} {round(100 * max(part) / widest)}" for name, part in zip(names, parts)))
    if not lying:
        same = sum(rows[y][x] == rows[y][left + right - x] for y in range(top, bottom + 1) for x in range(left, right + 1)) / ((bottom - top + 1) * (right - left + 1))
        out.append("Its left and right side are the same" if same > 0.93 else "Its left and right side differ")
    colors = []
    for n, name in enumerate(names):
        if lying:
            span = range(left + n * (right - left + 1) // 5, left + (n + 1) * (right - left + 1) // 5)
            points = [small.getpixel((x, y)) for x in span for y in range(GRID) if rows[y][x]]
        else:
            span = range(top + n * (bottom - top + 1) // 5, top + (n + 1) * (bottom - top + 1) // 5)
            points = [small.getpixel((x, y)) for y in span for x in range(GRID) if rows[y][x]]
        if points:
            colors.append(f"{name} {' and '.join(main_colors(points, 2))}")
    out.append("Colors: " + ", ".join(colors))
    return out
