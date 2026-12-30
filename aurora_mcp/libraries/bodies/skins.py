"""The skin of a face of one's own, painted by the painter of this computer (tools/extra_pictures.py): it sees our head from the front, with its nose, eyes and mouth where they are, and paints a person on it.
What it gave is laid back onto the head, dot by dot, with light and shadow as strong as on the heads of the game, so that it goes with the neck and takes every color of skin. Nobody's likeness is
painted: the painter is only told the words that facewords.py knows, never those of the user."""
import contextlib
import os
import random
import shutil
import zlib

import allowed
import facewords
import fetching
import progress
import settings
import turns
import visages
from shelf import bench
from visages import SIDE

PAINTER = fetching.Fetched("pictures", "painter", "image updates")
PATIENCE, KEPT = 60, 200  # seconds that somebody who makes a person waits for the graphics card, and so many paintings are kept for the next time
WISHED = "realistic"      # who says that gets a painted face in fast mode, too

PEOPLE = {"h": "a human", "e": "an elven", "d": "a dwarven", "o": "a half-orc", "g": "a gnomish", "a": "a halfling"}
AGES = ((0.15, "in their twenties, with smooth skin"), (0.4, "of about thirty-five"), (0.65, "of about fifty, with some wrinkles"), (2, "of seventy, with deep wrinkles"))
MOODS = ("calm", "wary", "proud", "tired", "stern", "thoughtful", "dry and amused", "gentle")  # nobody looks at the world with an empty face
MARKS = {"stubble": (0.4, "unshaven"), "freckles": (0.35, "with freckles"), "rough": (0.45, "with skin of wind and weather"), "dark": (0.4, "with painted lips and dark eyelids")}

DOTS = 1024                          # of the picture that the painter sees
LEFT, RIGHT, LOW, TOP = -0.62, 0.62, -0.12, 1.12  # what is on it: 1 is a head from the chin to the crown
FROM, TO, OVER = 0.66, 0.85, 115     # of half a face: from there on our own paint takes over, for beyond that a painter puts the ears. Until so many degrees it goes over into that
WIDE = 13                            # dots: what is larger than this is light and shadow, and what is smaller is skin
TONES = (2, 10, 25, 50, 75, 90, 98)  # of 100 dots of a face so many are darker than
MAN, WOMAN = (22, 58, 92, 128, 155, 177, 198), (26, 72, 108, 128, 146, 167, 186)  # this, on the heads of the game, with their brows and lashes
BROW = (0.025, 0.125, 4, 62)         # the brows lie so far above the eye, in parts of the head, and between so many degrees from the middle
EDGE = 32                            # so far from our outline, in thousandths of the picture, the painted part ends
THIN = 0.62                          # of what lies between the darkest hair and the skin only the darker part is hair
THICK, HAIRS = (10, 6), (36, 128)    # so many rows a brow of a man and of a woman is thick at most, and how dark and how light its hairs are
ALIKE = 0.8                          # so much of our outline and that of the painted head has to be the same


def front(face, back="#8a8f98"):
    """Our head from the front, as the painter sees it"""
    import glb
    import hairforms
    from PIL import Image
    light, _ = visages.painted(face)
    page = Image.new("L", (SIDE, SIDE))
    page.putdata([int(v) for row in reversed(light) for v in row])
    warm = Image.merge("RGB", [page.point([min(255, round(v * by)) for v in range(256)]) for by in (1.12, 0.86, 0.7)]).convert("RGBA")
    surface = visages.Surface(face)
    spots, laid, faces = visages.net(surface)
    spots = [(x * visages.WIDER, y, visages.settled(z, surface.eye)) for x, y, z in spots]
    part = glb.Part(glb.Material("face", (1, 1, 1, 1), warm, False), spots, hairforms.normals(spots, faces), laid, faces)
    return glb.draw([part], (DOTS, DOTS), glb.angle(180, 0), back=back, even=True, frame=(LEFT, RIGHT, LOW, TOP)).convert("RGB")


def around(picture):
    """What is no head on it: 255 where the gray lies that reaches in from its edges. White eyes and gray stubble are inside, so they count as head"""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    red, green, blue = picture.convert("RGB").filter(ImageFilter.GaussianBlur(1.5)).split()
    most, least = ImageChops.lighter(ImageChops.lighter(red, green), blue), ImageChops.darker(ImageChops.darker(red, green), blue)
    gray = Image.new("L", (picture.width + 2, picture.height + 2), 128)
    gray.paste(ImageChops.subtract(most, least).point([128 if v < 16 else 0 for v in range(256)]), (1, 1))
    ImageDraw.floodfill(gray, (0, 0), 255)
    return gray.crop((1, 1, picture.width + 1, picture.height + 1)).point([255 if v == 255 else 0 for v in range(256)]).filter(ImageFilter.MaxFilter(5))


def asked(words, body, seed):
    """What the painter is told about somebody. words, body and seed as of facewords.face_of"""
    face, chance = facewords.face_of(words, body, seed), random.Random(f"mood {body[:3]} {seed}")
    titles = [facewords.WORDS[key].title for key in words.split() if key in facewords.WORDS and facewords.WORDS[key].title and key not in (WISHED, "makeup", "freckles", "stubble", "weathered", "wrinkled")]
    mood = "" if {"smiling", "grim", "sad"} & {*words.split()} else chance.choice(MOODS)
    age = next(says for most, says in AGES if face.age <= most)
    marks = [says for name, (least, says) in MARKS.items() if getattr(face, name) >= least]
    who = ", ".join([f"{PEOPLE.get(body[2], 'a human')} {'woman' if body[1] == 'f' else 'man'} {age}", *titles, *marks, *([mood] if mood else [])])
    return (f"Repaint this head as a realistic hand painted character texture for a fantasy role playing game: {who}. An invented person with a face that one remembers. Keep exactly the same head shape, width, size, position and front view, "
            "eyes, nose, mouth, chin and ears stay exactly where they are. Bald, no hair, no beard, no hat, no neck. Matte natural skin with fine pores and soft shading, natural brown eyes with soft eyelashes, natural eyebrows, natural lips. "
            "Soft even light from the front, no strong shadows, no shine. Plain gray background, no text.")


def halves(face, picture):
    """What lies on the head of a picture from the front -> [the half at the left, that at the right], each {(row, column) of the paint: light}, and {the same: how much of it is to be used}"""
    small = picture.resize((DOTS // 3, DOTS // 3), 1)
    surface, dots, beside, wide = visages.Surface(face), small.convert("L").tobytes(), around(small).tobytes(), small.width
    inside = within(face, wide)
    out, much = [{}, {}], {}
    for k in range(SIDE):
        t = ((k + 0.5) / SIDE - 0.17) / 0.81
        if t < 0:
            continue
        row = [surface.place(visages.turned((n + 0.5) / SIDE), min(0.985, t)) for n in range(SIDE)]
        most = max(x for x, _, _ in row)
        for n, (x, _, z) in enumerate(row):
            if x > (TO + 0.04) * most:
                break
            much[k, n] = visages.even((TO - x / most) / (TO - FROM))
            x, z = x * visages.WIDER, visages.settled(z, surface.eye)
            v = (TOP - z) / (TOP - LOW) * wide - 0.5
            for side, half in zip((-1, 1), out):
                u = (side * x - LEFT) / (RIGHT - LEFT) * wide - 0.5
                a, b = int(u), int(v)
                if 0 <= a < wide - 1 and 0 <= b < wide - 1:
                    s, q, at = u - a, v - b, b * wide + a
                    half[k, n] = (dots[at] * (1 - s) + dots[at + 1] * s) * (1 - q) + (dots[at + wide] * (1 - s) + dots[at + wide + 1] * s) * q
                    much[k, n] = 0.0 if beside[at] else min(much[k, n], inside[at] / 255)
    return out, much


def within(face, wide):
    """How far inside our own outline each dot of a picture from the front lies, 255 is well inside. At the jaw a painter puts its shadow, and often a neck below it: neither belongs onto a cheek"""
    from PIL import Image, ImageFilter
    small = around(front(face)).resize((wide, wide), Image.Resampling.NEAREST)
    return small.filter(ImageFilter.MaxFilter(2 * (EDGE * wide // 1000) + 1)).filter(ImageFilter.GaussianBlur(EDGE * wide / 2500)).point([255 - v for v in range(256)]).tobytes()


def spread(values, wide, by=1, beside=None):
    """The same without what is smaller than wide dots. by: what they are taken times for that, for a picture has whole numbers. beside: what lies where they have nothing, else about the same as near it"""
    from PIL import Image, ImageFilter
    middle = sum(values.values()) / len(values)
    page = Image.new("L", (SIDE, SIDE), round(middle))
    page.putdata([max(0, min(255, round(by * values.get((k, n), values.get((k, max(0, n - 40)), middle) if beside is None else beside)))) for k in range(SIDE) for n in range(SIDE)])
    dots = page.filter(ImageFilter.GaussianBlur(wide)).tobytes()
    return {at: dots[at[0] * SIDE + at[1]] / by for at in values}


def toned(values, face):
    """As light and as dark as the faces of the game are, whatever the painter took for the color of that skin"""
    seen = sorted(v for (k, n), v in values.items() if 0.18 * SIDE < k < 0.93 * SIDE)
    stops = [(seen[int(len(seen) * share / 100)], a + (b - a) * face.woman) for share, a, b in zip(TONES, MAN, WOMAN)]
    stops = [(min(stops[0][0] - 1, seen[0]), 8.0), *stops, (max(stops[-1][0] + 1, seen[-1]), 226.0)]
    out = {}
    for at, v in values.items():
        (a, p), (b, q) = next((pair for pair in zip(stops, stops[1:]) if v <= pair[1][0]), stops[-2:])
        out[at] = p + (q - p) * min(1.0, max(0.0, (v - a) / max(1e-6, b - a)))
    return out


def brows(face, painted):
    """The brows of the painted person take the color of the hair, as those of the game do: -> {(row, column): light}. From above one comes to them first, and only below them to the lid and its shadows, which are
    as dark. So each column is followed down from the forehead, from the middle of the eye to both ends, and a brow goes on where it was in the column beside it"""
    surface = visages.Surface(face)
    row = lambda z: round((z * 0.81 + 0.17) * SIDE)
    columns = [n for n in range(SIDE // 2) if BROW[2] < visages.turned((n + 0.5) / SIDE) < BROW[3]]
    high, low, thick = row(surface.eye + BROW[1]), row(surface.eye + BROW[0]), round(THICK[0] + (THICK[1] - THICK[0]) * face.woman)
    soft = {(k, n): sum(those) / len(those) for k in range(low - thick, high + 3) for n in columns
            if (those := [painted[k + a, n + b] for a in (-1, 0, 1) for b in (-1, 0, 1) if (k + a, n + b) in painted])}  # a single light hair doesn't end it
    at = lambda k, n: soft.get((k, n), 255.0)
    band = sorted(painted[k, n] for k in range(low, high) for n in columns if (k, n) in painted)
    if not band:
        return {}
    skin, dark = band[int(0.7 * len(band))], band[int(0.04 * len(band))]
    most, out = dark + 0.6 * (skin - dark), {}

    def top(n, near=None):
        """Where it begins in this column, seen from above. near: where it did in the one beside it"""
        for k in range(high, low, -1) if near is None else range(min(high, near + 2), max(low, near - 3), -1):
            if at(k, n) < most and at(k - 1, n) < most + 6:
                return k
        return None
    middle = min(columns, key=lambda n: abs(surface.place(visages.turned((n + 0.5) / SIDE), surface.eye)[0] - surface.eye_at))
    for way in (1, -1):
        n, near = middle, top(middle)
        lowest = near
        while near is not None and n in columns and near < lowest + 4:  # one that goes up again after it came down is the shadow of the temple
            lowest = min(lowest, near)
            for k in range(near, max(low, near - thick), -1):
                if at(k, n) > most:
                    break
                if painted.get((k, n), dark) > dark + THIN * (most - dark):  # skin between the hairs, and at the edge
                    continue
                out[k, n] = HAIRS[0] + (HAIRS[1] - HAIRS[0]) * min(1.0, max(0.0, painted.get((k, n), dark) - dark) / max(1.0, most - dark))
            n += way
            near = top(n, near)
    return out if len(out) > 40 else {}


def laid(face, picture):
    """-> (light, dye) as of visages.painted, with the painted person on it. One half of the head is the mirror of the other, so the light comes from both sides alike"""
    (left, right), much = halves(face, picture)
    much = {at: min(v, much[at]) for at, v in spread(much, 2, 255, 0).items()}
    both = [spread(half, WIDE) for half in (left, right)]
    half, own = max(zip((left, right), both), key=lambda pair: sum(pair[0].values()))  # the lighter one shows more
    painted = toned({at: v - own[at] + (both[0][at] + both[1][at]) / 2 for at, v in half.items() if much[at] > 0}, face)
    light, dye = visages.painted(face)
    brow = brows(face, painted)
    calm = spread({(k, n): v for k, row in enumerate(light) for n, v in enumerate(row)}, WIDE)
    light, dye, steps = [row[:] for row in light], [row[:] for row in dye], {}
    for k in range(SIDE):  # at the side of the head it goes on as light as the cheek is
        edge = [painted[k, n] for n in range(SIDE) if 0.3 < much.get((k, n), 0) < 0.97 and (k, n) in painted]
        if edge:
            steps[k] = sum(edge) / len(edge)
    for k, row in enumerate(light):
        near = [steps[one] for one in range(k - 26, k + 27) if one in steps]
        cheek = sum(near) / len(near) if near else None
        for n in range(SIDE):
            if k < 0.17 * SIDE:  # the neck and the ear have their own place
                break
            side = visages.even((OVER - visages.turned((n + 0.5) / SIDE)) / (OVER - 50)) * visages.even((k / SIDE - 0.17) / 0.05)  # below the chin all lines meet
            if cheek is not None:  # what is rough on our own skin stays, and our own hollows go
                row[n] = max(2.0, min(248.0, row[n] + side * (0.9 * (cheek - calm[k, n]) + 0.5 * (calm[k, n] - row[n]))))
            if (share := much.get((k, n), 0)) and (k, n) in painted:
                row[n] = max(2.0, min(248.0, brow[k, n] if (k, n) in brow else row[n] * (1 - share) + painted[k, n] * share))
                dye[k][n] = int((k, n) in brow) if share > 0.5 else dye[k][n]
    return light, dye


def why_not(words):
    """"" if this face is to be painted, or what to say instead. " " says nothing: they don't want it, or don't know of it and nobody asked"""
    choice = settings.of("image help") if "image help" in settings.KNOWN else "off"  # the library with the pictures brings it along
    if choice != "on":
        return "a realistic face needs image help, which is off: guide(\"pictures\")" if WISHED in words.split() else " "
    if bench.hurried() and WISHED not in words.split():
        return " "
    if not PAINTER.it.installed():
        return "its face could be painted by the painter of this computer, which isn't here yet. imagine fetches it once: guide(\"pictures\")"
    return PAINTER.it.busy()


def fits(tool, given):
    """What the card on the page says about it, see shelf.Offer"""
    if tool != "make_person" or turns.game() or PAINTER.it.unfit() or not facewords.heard(str(given.get("who") or "")):
        return ""
    size = PAINTER.costs()
    return ("The skin of this face could be painted on your own computer, with pores, wrinkles and real eyes. That takes about 20 seconds for each new face."
            + (f" For the first time it fetches the painter: {size}. It looks there once a week for a newer one." if size else ""))


def then(tool, given):
    """They said yes on the page. If the card named what is fetched for it, that was allowed, too"""
    if PAINTER.lacks():
        allowed.go_online("painter", True)
        return ("The user has turned image help on. Call imagine once with their words for somebody: it fetches the painter. When that is done, call make_person once more with \"a realistic face\" and the name of that person, "
                "and every new face gets a painted skin from then on.")
    return "The user has turned image help on. Call make_person once more with \"a realistic face\" and the name of that person. Every new face gets a painted skin from now on."


def of(shelf, words, body, seed):
    """-> ((light, dye) or None for our own paint, what to say about it). shelf: a growths.Shelf. The skin lies in the hak, too, so that somebody keeps it with other hair, on another computer and without the painter"""
    import modelbox
    if "child" in words.split():  # no painter makes the face of a child, whatever is said
        return None, ""
    its = " ".join(key for key in words.split() if key != WISHED)  # whoever says it later is the same person
    face, name = facewords.face_of(words, body, seed), f"skin_{body[:3]}{seed:03}_{zlib.crc32(its.encode()) & 0xffff:04x}"
    if data := shelf.get(f"{name}.plt"):
        rows = [data[24 + 2 * SIDE * k:24 + 2 * SIDE * (k + 1)] for k in range(SIDE)]
        return ([[float(v) for v in row[::2]] for row in rows], [[int(n == modelbox.DYES.index("hair")) for n in row[1::2]] for row in rows]), ""
    picture, said = painting(face, words, body, seed, name, getattr(shelf, "paints", True))
    if not picture:
        return None, said
    paint = laid(face, picture)
    shelf.files[f"{name}.plt"] = visages.sheet(*paint)
    return paint, said


def own(face):
    """Our own paint of a face, as visages.painted gives it. It is kept on this computer, for to work it out takes a second. Whoever changes how it is painted gets it anew"""
    import inspect
    its = zlib.crc32(f"{face}{inspect.getsource(visages)}".encode())
    folder, dots = bench.data / "faces" / "own", SIDE * SIDE
    file = folder / f"{its:08x}.bin"
    with contextlib.suppress(OSError, zlib.error):
        if len(data := zlib.decompress(file.read_bytes())) == 2 * dots:
            return [[float(v) for v in data[k:k + SIDE]] for k in range(0, dots, SIDE)], [[*data[k:k + SIDE]] for k in range(dots, 2 * dots, SIDE)]
    light, dye = visages.painted(face)
    with contextlib.suppress(OSError):
        folder.mkdir(parents=True, exist_ok=True)
        beside = folder / f"{its:08x}.{os.getpid()}"
        beside.write_bytes(zlib.compress(bytes([min(255, max(0, round(v))) for row in light for v in row] + [v for row in dye for v in row])))
        os.replace(beside, file)
        for old in sorted(folder.glob("*.bin"), key=lambda one: -one.stat().st_mtime)[KEPT:]:
            old.unlink(missing_ok=True)
    return light, dye


def painting(face, words, body, seed, name, anew=True):
    """-> (what the painter made of our head or None, what to say about it). It is kept: what was shown is what is made. anew: whether one may be painted that isn't there yet"""
    from PIL import Image
    folder = bench.data / "faces"
    if (kept := folder / f"{name}.png").is_file():
        with contextlib.suppress(OSError, SyntaxError, ValueError), Image.open(kept) as one:  # one that isn't whole is painted anew
            return one.convert("RGB"), "painted by the painter of this computer"
    if not anew:
        return None, ""
    if why := why_not(words):
        return None, why.strip()
    progress.say("Paints the face")
    shutil.rmtree(now := folder / "now", ignore_errors=True)
    now.mkdir(parents=True, exist_ok=True)
    front(face).save(now / "front.png")
    try:
        for turn in range(2):  # now and then a painter makes a head of its own, on which ours has no place
            for file in PAINTER.it.paint(asked(words, body, seed), now, many=1, like=[now / "front.png"], seed=1000 * seed + turn, patience=PATIENCE):
                with Image.open(file) as one:
                    picture = one.convert("RGB")
                if alike(face, picture) >= ALIKE:
                    picture.save(now / "whole.png")  # beside it first: half a picture under its name would be there for good
                    os.replace(now / "whole.png", kept)
                    for old in sorted(folder.glob("*.png"), key=lambda one: -one.stat().st_mtime)[KEPT:]:
                        old.unlink(missing_ok=True)
                    return picture, "painted by the painter of this computer"
        return None, "the painter made two heads of another shape, so its skin is our own paint"
    except Exception as err:  # it is only the skin: somebody has a face without it, too
        return None, f"not painted: {err}"
    finally:
        with contextlib.suppress(OSError):
            shutil.rmtree(now)


def alike(face, picture):
    """How much of our head and of the painted one lies in the same place, 0 to 1. Below the chin a painter likes to add a neck, and that does no harm"""
    from PIL import Image, ImageChops
    size = (256, 256)
    ours, theirs = (around(one.resize(size, 1)).point([0 if v else 255 for v in range(256)]) for one in (front(face), picture))
    cut = round((TOP - 0.1) / (TOP - LOW) * size[1])
    ours, theirs = (one.crop((0, 0, size[0], cut)) for one in (ours, theirs))
    both, any_ = ImageChops.darker(ours, theirs), ImageChops.lighter(ours, theirs)
    return both.histogram()[255] / max(1, any_.histogram()[255])
