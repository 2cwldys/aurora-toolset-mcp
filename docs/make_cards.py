#!/usr/bin/env python3
"""make_cards.py -- the picture cards under "What it can build" in the README.

    runtime\\python.exe docs\\make_cards.py            draw all cards, and write the gallery into README.md
    runtime\\python.exe docs\\make_cards.py --check    is the gallery in README.md the one that is written here, and is every card there?

A new card: a line in CARDS, then run it. The words are part of the picture, so they never wrap, however wide the page is.
Drawing needs Windows for its fonts, and Pillow, which is in the runtime of this project. The finished cards are in git.
"""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
README, IMAGES = HERE.parent / "README.md", HERE / "images"
START, END = "<!-- cards: docs/make_cards.py writes them -->", "<!-- /cards -->"
WIDE, HIGH, SHOWN = 528, 322, 264  # drawn twice as large as it is shown, for sharp screens
NIGHT, GOLD, PALE = (13, 18, 38), (245, 223, 160), (224, 230, 244)

# (name, title, one short line, where a click leads, picture, its left top corner and width there). A drawn one has a function instead of a picture
CARDS = (
    ("areas", "Areas", "Hills, water, roads, houses, light", "#-an-area-that-got-too-small", "banner.jpg", (60, 270, 720)),
    ("caves", "Caves and castles", "Rooms, light and fog from a sentence", "#-caves-castles-and-houses", "caves.jpg", (0, 5, 640)),
    ("rooms", "Furnished rooms", "28 kinds, from crypt to tavern", "#rooms-furnish-themselves", "rooms.jpg", (100, 274, 434)),
    ("ways", "Ways between them", "Doors and zones, linked both ways", "#it-links-areas", "cliff.jpg", (160, 30, 480)),
    ("tilesets", "Tilesets", "Use, change, or make your own", "#-tilesets", "blend.jpg", (972, 40, 478)),
    ("sounds", "Sounds", "Crows at dawn, a mill that creaks", "#-sounds", "sounds.jpg", (110, 90, 720)),
    ("people", "People", "One sentence, and there they are", "#-people-clothes-and-colors", "people.jpg", (480, 0, 610)),
    ("weapons", "Weapons", "Any look, any glow, runes and gems", "#-weapons-from-a-sentence", "weapons.jpg", (0, 470, 800)),
    ("things", "Things", "Say how it looks, and it is there", "#-things-from-a-sentence", "things.jpg", (300, 345, 550)),
    ("monsters", "Monsters", "With movements and a voice", "#monsters", "monsters.jpg", (430, 0, 600)),
    ("models", "New models", "From Blender into your palette", "#-new-models", "models.jpg", (0, 0, 818)),
    ("loot", "Loot and shops", "Chests, traps, treasure, merchants", "#it-makes-items", "rooms.jpg", (750, 274, 434)),
    ("encounters", "Encounters", "Ambushes that wait for players", "docs/USING.md#ambushes-and-waves", "persons.jpg", (396, 632, 790)),
    ("stories", "Stories", "Talks with choices, and a journal", "#it-writes-conversations", "conversation.gif", (0, 0, 560)),
    ("scripts", "Scripts", "Written, compiled, and corrected", "#it-writes-scripts-and-fixes-its-mistakes", "script.gif", (0, 40, 560)),
    ("tables", "Haks and tables", "Explained, checked, joined, packed", "docs/USING.md#haks-and-2da-tables", "table", ()),
    ("look", "Look first", "In your browser, before it is made", "#-look-first-then-make", "tags.jpg", (0, 0, 1178)),
    ("others", "Ready for others", "One .zip with all that players need", "#-give-it-to-others", "folder", ()),
)


def gallery():
    """The cards as the README shows them: next to each other, as many as there is room for"""
    rows = [f'<a href="{link}"><img src="docs/images/card_{name}.webp" alt="{title}: {line[0].lower() if line[1].islower() else line[0]}{line[1:]}" width="{SHOWN}"></a>'
            for name, title, line, link, *_ in CARDS]
    return "\n".join([START, *rows, END])


def readme(write=False):
    """Is the gallery in the README the one that is written here?"""
    text = README.read_text("utf-8")
    wanted = text[:text.index(START)] + gallery() + text[text.index(END) + len(END):]
    if write and wanted != text:
        README.write_text(wanted, "utf-8", newline="\n")
    return text == wanted


def wrong():
    """What is missing or old"""
    out = [] if readme() else ["README.md: its cards are old. Run: runtime\\python.exe docs\\make_cards.py"]
    names = {f"card_{name}.webp" for name, *_ in CARDS}
    there = {path.name for path in IMAGES.glob("card_*.webp")}
    return out + [f"docs/images/{name} isn't there: draw it" for name in sorted(names - there)] + [f"docs/images/{name} belongs to no card" for name in sorted(there - names)]


# ---- drawing -----------------------------------------------------------
def font(name, size):
    from PIL import ImageFont
    return ImageFont.truetype(f"C:/Windows/Fonts/{name}.ttf", size)


def table():
    """A 2da table, as one sees it in an editor. Its rows are made up"""
    from PIL import Image, ImageDraw
    image = Image.new("RGB", (WIDE, HIGH), (20, 26, 48))
    draw, mono = ImageDraw.Draw(image), font("consola", 21)
    rows = ("     LABEL         RACE     SIZE  SOUND", "4001 BogBrute      c_bog    3     614", "4002 FrostTroll    c_frost  4     615", "4003 GeodeGolem    c_geode  5     ****",
            "4004 GeodeWhelp    c_geode  2     617", "4005 StormWolf     c_storm  3     618", "4006 AshDrake      c_ash    6     619")
    for i, row in enumerate(rows):
        if i == 3:
            draw.rectangle((0, 22 + 32 * i, WIDE, 52 + 32 * i), fill=(74, 32, 38))
        draw.text((20, 24 + 32 * i), row[:5], font=mono, fill=(201, 154, 59))
        draw.text((20 + 5 * draw.textlength("0", font=mono), 24 + 32 * i), row[5:], font=mono, fill=GOLD if not i else (255, 178, 168) if i == 3 else (178, 194, 226))
    return image


def folder():
    """What players get: one folder"""
    from PIL import Image, ImageDraw
    image = Image.new("RGB", (WIDE, HIGH), (20, 26, 48))
    draw, plain = ImageDraw.Draw(image), font("segoeui", 27)

    def icon(x, y, color):
        draw.rounded_rectangle((x, y + 4, x + 20, y + 16), 4, fill=color)
        draw.rounded_rectangle((x, y + 9, x + 38, y + 34), 5, fill=color)
    rows = ((0, "Millbrook 1.0", GOLD), (1, "modules", PALE), (1, "hak", PALE), (1, "music", PALE), (1, "portraits", PALE))
    for i, (deep, words, color) in enumerate(rows):
        x, y = 40 + 62 * deep, 18 + 42 * i
        if deep:
            draw.line((58, 58, 58, y + 20, x - 8, y + 20), fill=(92, 104, 140), width=2)
        icon(x, y, (201, 154, 59) if deep else (232, 186, 92))
        draw.text((x + 54, y - 1), words, font=plain, fill=color)
    draw.rounded_rectangle((350, 48, 478, 188), 12, fill=(123, 92, 196))
    draw.rectangle((406, 48, 422, 140), fill=(224, 214, 250))
    for y in range(48, 140, 16):
        draw.rectangle((406, y, 414, y + 7), fill=(92, 66, 160))
    draw.rounded_rectangle((402, 128, 426, 160), 5, fill=GOLD)
    return image


def crop(name, at):
    """The part of a picture that the card shows. Of a moving one, a frame from its second half"""
    from PIL import Image
    image = Image.open(IMAGES / name)
    if getattr(image, "n_frames", 1) > 1:
        image.seek(image.n_frames * 2 // 3)
    left, top, wide = at
    return image.convert("RGB").resize((WIDE, HIGH), Image.LANCZOS, (left, top, left + wide, top + wide * HIGH / WIDE))


def card(title, line, picture):
    from PIL import Image, ImageDraw, ImageFilter
    shade = Image.new("L", (1, HIGH))  # dark at the bottom, where the words are
    shade.putdata([int(250 * min(1, max(0, (y / HIGH - 0.36) / 0.42)) ** 1.25) for y in range(HIGH)])
    image = Image.composite(Image.new("RGB", (WIDE, HIGH), NIGHT), picture, shade.resize((WIDE, HIGH)))
    head, small = font("palab", 43), font("segoeui", 27)
    for words, face in ((title, head), (line, small)):
        if face.getlength(words) > WIDE - 44:
            raise SystemExit(f"{words!r} is too long for a card")
    glow = Image.new("L", (WIDE, HIGH))
    ImageDraw.Draw(glow).text((24, HIGH - 102), title, font=head, fill=255)
    image.paste((0, 0, 0), (0, 3), glow.filter(ImageFilter.GaussianBlur(4)))
    draw = ImageDraw.Draw(image)
    draw.text((24, HIGH - 102), title, font=head, fill=GOLD)
    draw.text((25, HIGH - 49), line, font=small, fill=PALE)

    def rounded(inset, width=0):
        """The card's outline, drawn four times as large and made small again: smooth corners"""
        big = Image.new("L", (WIDE * 4, HIGH * 4))
        ImageDraw.Draw(big).rounded_rectangle((inset * 4, inset * 4, (WIDE - inset) * 4 - 1, (HIGH - inset) * 4 - 1), (22 - inset) * 4, fill=None if width else 255, outline=255 if width else None, width=width * 4)
        return big.resize((WIDE, HIGH), Image.LANCZOS)
    image.paste((201, 154, 59), (0, 0), rounded(0, 3).point(lambda v: v * 3 // 4))
    image.putalpha(rounded(0))
    return image


def draw():
    for name, title, line, _, picture, at in CARDS:
        image = card(title, line, crop(picture, at) if at else globals()[picture]())
        image.save(IMAGES / f"card_{name}.webp", quality=84, method=6)
    names = {f"card_{name}.webp" for name, *_ in CARDS}
    for old in IMAGES.glob("card_*.webp"):
        if old.name not in names:
            old.unlink()


def main():
    parser = argparse.ArgumentParser(description="Draws the picture cards of the README")
    parser.add_argument("--check", action="store_true", help="draw nothing, only say what is old or missing")
    if parser.parse_args().check:
        print("\n".join(faults := wrong()) or f"{len(CARDS)} cards, all in order")
        return 1 if faults else 0
    draw()
    readme(write=True)
    print(f"{len(CARDS)} cards, {sum(path.stat().st_size for path in IMAGES.glob('card_*.webp')) // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
