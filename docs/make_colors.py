"""Draws the chart of all colors and styles of colortext.py for the wiki, docs/images/colortext_chart.webp: runtime/python.exe docs/make_colors.py"""
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME / "aurora_mcp"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import colortext  # noqa: E402

SAYS = {"emote": "*nods slowly*", "whisper": "Not so loud.", "shout": "To arms!", "thought": "He is lying.", "warning": "The ice is thin.", "hint": "Press the third stone.", "quest": "Find the lantern.",
        "place": "Old Mine", "person": "Hilda Ironbrow", "item": "Moon Lantern", "magic": "Blue Oath", "holy": "Bless you.", "fire": "dragon fire", "ice": "winter's breath", "poison": "viper's kiss",
        "blood": "the red altar"}


def font(size, bold=False):
    for name in ("segoeuib.ttf" if bold else "segoeui.ttf", "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def chart(wide=1480):
    names, styles = [*colortext.NAMED.items()], [*colortext.STYLES.items()]
    page = Image.new("RGB", (wide, 640), (22, 24, 30))
    draw = ImageDraw.Draw(page)
    for title, x in (("Colors", 48), ("Styles", 788)):
        draw.text((x, 26), title, (236, 226, 204), font(34, True))
    for n, (name, color) in enumerate(names):
        x, y = 48 + n % 2 * 350, 92 + n // 2 * 52
        draw.rounded_rectangle((x, y + 4, x + 34, y + 38), 8, color, (90, 92, 100))
        draw.text((x + 50, y), f"<{name}>", (color if name != "black" else (150, 150, 150)), font(27))
    for n, (name, color) in enumerate(styles):
        x, y = 788 + n % 2 * 340, 92 + n // 2 * 65
        draw.text((x, y), f"<{name}>", (132, 136, 148), font(19))
        draw.text((x, y + 22), SAYS[name], color, font(27))
    return page


if __name__ == "__main__":
    chart().save(HOME / "docs" / "images" / "colortext_chart.webp", quality=90, method=6)
