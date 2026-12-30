"""The camera of a phone, for tests: it reads the square picture that toolset/page/scancode.js draws, as the standard says it (ISO/IEC 18004), and mends nothing that is wrong in it"""


def read(rows):
    """rows: rows of squares, true for a dark one. Sizes 1 to 6, strength M -> the text. An AssertionError if a single square is wrong"""
    wide, dark = len(rows), lambda x, y: int(rows[y][x])
    size = (wide - 17) // 4
    about = [dark(8, y) for y in (0, 1, 2, 3, 4, 5, 7, 8)] + [dark(x, 8) for x in (7, 5, 4, 3, 2, 1, 0)]
    again = [dark(x, 8) for x in range(wide - 1, wide - 9, -1)] + [dark(8, y) for y in range(wide - 7, wide)]
    assert about == again, "both places say the same"
    number = int("".join(map(str, reversed(about))), 2) ^ 0b101010000010010
    assert number >> 13 == 0, "strength M"
    mask = number >> 10 & 7
    over = [lambda x, y: (x + y) % 2, lambda x, y: y % 2, lambda x, y: x % 3, lambda x, y: (x + y) % 3, lambda x, y: (y // 2 + x // 3) % 2, lambda x, y: x * y % 2 + x * y % 3,
            lambda x, y: (x * y % 2 + x * y % 3) % 2, lambda x, y: ((x + y) % 2 + x * y % 3) % 2][mask]
    fixed = {(x, y) for x in range(wide) for y in range(wide) if x < 9 and y < 9 or x > wide - 9 and y < 9 or x < 9 and y > wide - 9 or 6 in (x, y) or size > 1 and wide - 9 <= x < wide - 4 and wide - 9 <= y < wide - 4}
    bits, up = [], True
    for right in [*range(wide - 1, 6, -2), 5, 3, 1]:
        for y in range(wide - 1, -1, -1) if up else range(wide):
            bits += [dark(x, y) ^ (not over(x, y)) for x in (right, right - 1) if (x, y) not in fixed]
        up = not up
    more, blocks, each = [(10, 1, 16), (16, 1, 28), (26, 1, 44), (18, 2, 32), (24, 2, 43), (16, 4, 27)][size - 1]
    sent = [int("".join(map(str, bits[n:n + 8])), 2) for n in range(0, blocks * (more + each) * 8, 8)]
    parts = [sent[n:blocks * each:blocks] + sent[blocks * each + n::blocks] for n in range(blocks)]

    def times(a, b):
        got = 0
        while b:
            got, a, b = got ^ (a if b & 1 else 0), a << 1 ^ (0x11d if a & 128 else 0), b >> 1
        return got
    for part in parts:
        point = 1
        for _ in range(more):  # each of these sums is 0 if nothing is broken
            value = 0
            for one in part:
                value = times(value, point) ^ one
            assert value == 0, "a byte is wrong"
            point = times(point, 2)
    text = "".join(f"{one:08b}" for part in parts for one in part[:each])
    assert text[:4] == "0100"
    return bytes(int(text[n:n + 8], 2) for n in range(12, 12 + int(text[4:12], 2) * 8, 8)).decode()


def seen(picture, size=4):
    """The squares of a code in a picture of it, a PIL.Image that shows it with its white edge and nothing around it -> rows for read()"""
    points, wide = picture.convert("L"), 17 + 4 * size + 8
    return [[points.getpixel((round((x + 4.5) * points.width / wide), round((y + 4.5) * points.height / wide))) < 128 for x in range(wide - 8)] for y in range(wide - 8)]
