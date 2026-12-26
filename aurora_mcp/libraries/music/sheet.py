"""The notes of a tune as a picture for the page where one listens to it: who plays when, and how high. The tune is gold, the second voice red, chords green, the bass copper, drums violet"""
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE = (1640, 224)  # twice as large as the page shows it
COLORS = {"pad": (74, 88, 128), "chords": (98, 170, 142), "bass": (206, 122, 80), "drums": (160, 136, 206), "second": (226, 112, 104), "lead": (255, 204, 110)}  # what is behind first
GROUND, BARS = (22, 24, 32), (46, 50, 64)
EDGE, BEAT = 14, 34  # above and below all, and the strip at the bottom that the drums have for themselves


def drawn(tune):
    """tune: a composer.Tune -> a picture"""
    wide, high = SIZE
    page = Image.new("RGB", SIZE, GROUND)
    pen, light = ImageDraw.Draw(page), Image.new("RGB", SIZE, 0)
    bright = ImageDraw.Draw(light)
    across = lambda second: second / tune.seconds * wide
    for bar in range(4, tune.bars, 4):
        pen.line([(across(bar * tune.bar), 0), (across(bar * tune.bar), high)], fill=BARS, width=2)
    pitches = [note.pitch for part, notes in tune.notes.items() if part != "drums" for note in notes]
    low, far = min(pitches), max(12, max(pitches) - min(pitches))
    floor = high - EDGE - BEAT * bool(tune.notes.get("drums"))
    boxes = []
    for part, color in COLORS.items():
        thick = 5 if part == "lead" else 3
        for note in tune.notes.get(part) or ():
            y = high - EDGE - 6 - 7 * (note.kind != "dum") if part == "drums" else floor - (note.pitch - low) / far * (floor - EDGE)
            left = across(note.start)
            right = left + 3 if part == "drums" else max(left + 4, across(min(note.start + note.long, tune.seconds)) - 2)
            boxes.append((left, y - thick, right, y + thick, thick, tuple(round(c * (0.55 + 0.15 * min(3, note.loud))) for c in color)))
    for *box, round_, color in boxes:
        bright.rounded_rectangle(box, round_, fill=tuple(c // 2 for c in color))
    page = ImageChops.add(page, light.filter(ImageFilter.GaussianBlur(7)))
    pen = ImageDraw.Draw(page)
    for *box, round_, color in boxes:
        pen.rounded_rectangle(box, round_, fill=color)
    return page
