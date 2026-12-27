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

# Tunes to listen to: (name of the file in docs/music, title, one short line). GitHub shows no player in a page, so a click fetches the file
TUNES = (
    ("tavern_dance", "Tavern dance", "Merry, with real instruments"),
    ("chapel_harp", "Chapel harp", "Quiet, with real instruments"),
    ("dungeon_synth", "Dungeon synth", "Dark, like from an old tape"),
    ("chiptune", "Chiptune", "As an old game would play it"),
)
# Voices in the same way, from docs/voices: a program's voices, nobody real
VOICES = (
    ("innkeeper", "Innkeeper", "\u201cCome in, come in!\u201d"),
    ("dwarf_guard", "Dwarf guard", "\u201cHalt!\u201d He shouts it"),
    ("old_wizard", "Old wizard", "\u201cThree stones guard \u2026\u201d"),
    ("spy", "Elf spy", "\u201cQuiet.\u201d She whispers"),
)
FETCHED = "https://github.com/2cwldys/aurora-toolset-mcp/raw/main/docs"
HEARD = (("tune", "music", TUNES), ("voice", "voices", VOICES))


def listened(kind, folder, some):
    """The tunes or voices as the README shows them"""
    rows = [f'<a href="{FETCHED}/{folder}/{name}.mp3"><img src="docs/images/{kind}_{name}.webp" alt="{title}: {line}" title="Listen to it" width="{SHOWN * 3 // 4}"></a>' for name, title, line in some]
    return "\n".join([f"<!-- {folder}: docs/make_cards.py writes it -->", *rows, f"<!-- /{folder} -->"])


def gallery():
    """The cards as the README shows them: next to each other, as many as there is room for"""
    rows = [f'<a href="{link}"><img src="docs/images/card_{name}.webp" alt="{title}: {line[0].lower() if line[1].islower() else line[0]}{line[1:]}" width="{SHOWN}"></a>'
            for name, title, line, link, *_ in CARDS]
    return "\n".join([START, *rows, END])


def readme(write=False):
    """Is the gallery in the README the one that is written here?"""
    text = README.read_text("utf-8")
    wanted = text[:text.index(START)] + gallery() + text[text.index(END) + len(END):]
    for one in HEARD:
        made = listened(*one)
        first, last = made.split("\n")[0], made.split("\n")[-1]
        wanted = wanted[:wanted.index(first)] + made + wanted[wanted.index(last) + len(last):]
    if write and wanted != text:
        README.write_text(wanted, "utf-8", newline="\n")
    return text == wanted


def wrong():
    """What is missing or old"""
    out = [] if readme() else ["README.md: its cards are old. Run: runtime\\python.exe docs\\make_cards.py"]
    names = {f"card_{name}.webp" for name, *_ in CARDS} | {f"{kind}_{name}.webp" for kind, _, some in HEARD for name, *_ in some}
    there = {path.name for some in ("card_*.webp", "tune_*.webp", "voice_*.webp") for path in IMAGES.glob(some)}
    out += [f"docs/{folder}/{name}.mp3 isn't there" for _, folder, some in HEARD for name, *_ in some if not (HERE / folder / f"{name}.mp3").is_file()]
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


def staff(ground, notes):
    """Five lines and some notes on them: (how far to the right, how high from the lowest line, is it a short one)"""
    from PIL import Image, ImageDraw
    big = Image.new("RGB", (WIDE * 2, HIGH * 2), ground)
    draw = ImageDraw.Draw(big)
    line, low = 38, 350
    for n in range(5):
        draw.line((0, low - n * line, WIDE * 2, low - n * line), fill=tuple(c + 44 for c in ground), width=3)
    for x, high, short in notes:
        y = low - high * line // 2
        draw.ellipse((x - 25, y - 18, x + 25, y + 18), fill=GOLD)
        draw.line((x + 22, y, x + 22, y - 128), fill=GOLD, width=6)
        if short:
            draw.polygon(((x + 20, y - 130), (x + 62, y - 78), (x + 52, y - 44), (x + 46, y - 74), (x + 20, y - 92)), fill=GOLD)
    return big.resize((WIDE, HIGH), Image.LANCZOS)


def bust(ground, waves, seed):
    """Somebody who speaks: a head and shoulders, and the waves of the voice, more of them for a louder one"""
    from PIL import Image, ImageDraw
    big = Image.new("RGB", (WIDE * 2, HIGH * 2), ground)
    draw, light = ImageDraw.Draw(big), tuple(c + 62 for c in ground)
    draw.ellipse((seed, 60, seed + 150, 230), fill=light)
    draw.pieslice((seed - 90, 236, seed + 240, 560), 180, 360, fill=light)
    for n in range(waves):
        far = 70 + 62 * n
        draw.arc((seed + 170 - far, 150 - far, seed + 170 + far, 150 + far), -38, 38, fill=GOLD, width=11)
    return big.resize((WIDE, HIGH), Image.LANCZOS)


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
    for (name, title, line), ground, notes in zip(TUNES, ((74, 40, 24), (30, 52, 84), (44, 26, 62), (18, 66, 58)), (
            ((120, 1, 1), (270, 3, 1), (420, 5, 1), (570, 4, 1), (720, 6, 1), (900, 3, 0)), ((160, 0, 0), (400, 2, 0), (640, 4, 0), (880, 7, 0)),
            ((200, 1, 0), (520, 0, 0), (840, -1, 0)), ((110, 0, 1), (230, 4, 1), (350, 7, 1), (470, 0, 1), (590, 4, 1), (710, 7, 1), (830, 2, 1), (950, 6, 1)))):
        card(title, line, staff(ground, notes)).save(IMAGES / f"tune_{name}.webp", quality=84, method=6)
    for (name, title, line), ground, waves in zip(VOICES, ((78, 44, 30), (62, 36, 36), (40, 40, 78), (26, 58, 50)), (3, 5, 3, 1)):
        card(title, line, bust(ground, waves, 330)).save(IMAGES / f"voice_{name}.webp", quality=84, method=6)
    for name, title, line, _, picture, at in CARDS:
        image = card(title, line, crop(picture, at) if at else globals()[picture]())
        image.save(IMAGES / f"card_{name}.webp", quality=84, method=6)
    names = {f"card_{name}.webp" for name, *_ in CARDS}  # tunes and voices keep theirs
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
