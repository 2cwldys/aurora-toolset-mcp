"""The picture that players see while an area loads, as the game keeps it. It shows a strip of 800 x 256 dots across the screen, but its picture is a square of 512: the lower half of that holds the left 400
dots of the strip from its left edge on, the upper half the right 400 up to its right edge. In the strip lies what one looks at, in a thin frame, and beside it all is black. Engine."""
from PIL import Image, ImageDraw

STRIP, SQUARE, HALF = (800, 256), 512, 400
PANE = (32, 2, 769, 253)  # of the strip: left, top, right and bottom of what lies in the frame
FRAME = (((30, 0, 770, 254), "#5c3a1e"), ((31, 1, 769, 253), "#d3a877"))  # a dark line, and a light one within it


def framed(picture, frame=True):
    """A picture of the size of the pane, or cut to it before -> the strip as the game shows it"""
    left, top, right, bottom = PANE
    strip = Image.new("RGB", STRIP)
    strip.paste(picture.convert("RGB").resize((right - left, bottom - top), Image.Resampling.LANCZOS), (left, top))
    for box, color in FRAME if frame else ():
        ImageDraw.Draw(strip).rectangle(box, outline=color)
    return strip


def folded(strip):
    """The strip -> the square picture that goes into a hak. In what the game never shows of a half the strip goes on, as in the game's own: a smaller copy of the picture blends over that edge"""
    square, spare = Image.new("RGB", (SQUARE, SQUARE)), SQUARE - HALF
    square.paste(strip.crop((0, 0, SQUARE, STRIP[1])), (0, STRIP[1]))
    square.paste(strip.crop((HALF - spare, 0, STRIP[0], STRIP[1])), (0, 0))
    return square


def unfolded(square):
    """The square picture out of the game or a hak -> the strip as the game shows it"""
    square = square.convert("RGB")
    if square.size != (SQUARE, SQUARE):
        square = square.resize((SQUARE, SQUARE), Image.Resampling.LANCZOS)
    strip = Image.new("RGB", STRIP)
    strip.paste(square.crop((0, STRIP[1], HALF, SQUARE)), (0, 0))
    strip.paste(square.crop((SQUARE - HALF, 0, SQUARE, STRIP[1])), (HALF, 0))
    return strip
