"""What somebody sees of a change of the game's numbers before they say yes: the things it is about with their pictures out of the game, each with what it was and what it will be, and below it the lines of the answer"""
import textwrap

from PIL import Image, ImageDraw, ImageFont

import doll
import gamechanges
import reading
from gamepictures import read_picture
from shelf import bench
from thingnames import LETTER

ICONS = {"spell": ("IconResRef", ""), "feat": ("ICON", ""), "class": ("Icon", ""), "skill": ("Icon", ""), "creature": ("PORTRAIT", "_m")}  # where the name of the picture of a thing stands, and what follows it
MOST, WIDE, HIGH, WORDS = 6, 1200, 128, 112  # things in one picture; its width in dots, how high they are at most, and how much of it is for words
BACK, SOFT, BRIGHT, GOLD = "#1b1712", "#a99c86", "#f3ead8", "#dcb767"
PARTS = {"ModelPart1": 11, "ModelPart2": 11, "ModelPart3": 11}  # a plain one of its kind


def look(on, names, kind, row):
    """The picture of a thing in the game, or None: an item as it lies in the inventory, the sign of a spell or a feat, the face of a creature"""
    if kind == "item":
        return doll.lying({"BaseItem": row, **PARTS}, on)
    if kind not in ICONS:
        return None
    column, end = ICONS[kind]
    try:
        table = names.words(kind).table
        name = table.rows[row][table.column(column)]
    except (ValueError, IndexError, AttributeError):  # an older table, or a made-up one
        return None
    data = next((data for file in (f"{name}{end}.tga", f"{name}{end[1:]}.tga") if (data := on.pictures.find(file.lower()))), None) if name else None
    if not data:
        return None
    picture = read_picture(data, ".tga").convert("RGBA")
    return picture.crop((0, 0, picture.width, round(picture.height * 100 / 128))) if kind == "creature" else picture  # a portrait has nothing in the lowest part of its file


def shown(names, lines):
    """[(name, line, kind, row)] of the things that get another number, each name once: a goblin has six looks"""
    out = {}
    for line in lines:
        for kind, row in line.things if line.before != line.after else ():
            name = LETTER.sub("", names.title(kind, row)) if names.kinds[kind].loose else names.title(kind, row) if len(line.things) > 1 else line.who
            out.setdefault((name, line.after), (name, line, kind, row))
    return [*out.values()][:MOST]


def strip(on, names, lines):
    """These things beside each other, each with its picture and what becomes of it, or None if none of them has a picture"""
    things = shown(names, lines)
    looks = [look(on, names, kind, row) for *_, kind, row in things]
    if not any(looks):
        return None
    wide, title, small = WIDE // max(2, len(things)), ImageFont.load_default(23), ImageFont.load_default(20)
    looks = [one and one.resize([round(side * min(2.0, HIGH / one.height, (wide - 20) / one.width)) for side in one.size], Image.LANCZOS) for one in looks]
    top = max(one.height for one in looks if one) + 18
    out = Image.new("RGB", (WIDE, top + WORDS), BACK)
    draw, left = ImageDraw.Draw(out), (WIDE - wide * len(things)) // 2
    for n, ((name, line, *_), picture) in enumerate(zip(things, looks)):
        middle, high = left + wide * n + wide // 2, top + 2
        if picture:
            out.paste(picture, (middle - picture.width // 2, (top - picture.height) // 2), picture)
        for words, font, color, rows in ((name, title, GOLD, 1), (line.before, small, SOFT, 1), (line.after, small, BRIGHT, 2)):
            for part in textwrap.wrap(words, max(8, int(wide / (font.size * 0.55)) - 2), max_lines=rows, placeholder=" ..."):
                draw.text((middle, high), part, fill=color, font=font, anchor="ma")
                if color == BRIGHT and part[:8] == words[:8]:  # an arrow in front of what it will be: the font has none
                    tip, there = middle - draw.textlength(part, font) / 2 - 12, high + font.size * 0.62
                    draw.line([(tip - 18, there), (tip - 5, there)], fill=color, width=2)
                    draw.polygon([(tip - 7, there - 5), (tip, there), (tip - 7, there + 5)], fill=color)
                high += int(font.size * 1.25)
    return out


def title_of(plan):
    """What the page is called: "Arrow: 500 in one stack", "Changes: Arrow, Bolt, Bullet and 2 more" """
    lines = [line for done in plan.dones for line in done.lines]
    if len(lines) == 1:
        return f"{lines[0].who}: {lines[0].after}"
    who = [*dict.fromkeys(name for line in lines for name in line.who.split(", "))]
    if len(who) > 4:
        who[3:] = [f"{len(who) - 3} more"]
    return f"Changes: {' and '.join(filter(None, (', '.join(who[:-1]), who[-1])))}" if who else ", ".join(dict.fromkeys(wish.card.title for wish in plan.answers)) or "The numbers of the game"


def page(plan, what):
    """-> its scene"""
    on, parts, names = bench.stage_for(plan.files), [], plan.names
    for done in plan.dones:
        picture = strip(on, names, done.lines)
        tables = gamechanges.tables_told({f"{cell.table.removesuffix('.2da')}.2da" for cell in done.cells})
        parts.append(reading.part("\n".join([*gamechanges.lines_told(done, "→"), *done.notes]), done.title, marks=[[table, "", ""] for table in tables]) | ({"picture": on.flat(picture)} if picture else {}))
    parts += [reading.part("\n".join([*wish.card.lines("Answer"), *(f"Instead: {way}" for way in gamechanges.ways(wish))]), wish.card.title) for wish in plan.answers]
    parts += [reading.part("\n".join(plan.unclear), "Not understood, and nothing is done for it")] * bool(plan.unclear)
    notes = [*dict.fromkeys(line for done in plan.dones if done.wish for line in gamechanges.goes_along(done.wish.card)), *plan.notes]
    parts += [reading.part("\n".join(notes), "Good to know")] * bool(notes)
    return on.written("make_rule", {"title": title_of(plan), "said": "; ".join(gamechanges.lines_of(what)), "read": parts, "state": "preview", "number": bench.next_preview()})


def listed(title, what, lines):
    """The same for what only answers: which numbers are others by now, or which there are"""
    return bench.stage_for().written("make_rule", {"title": title, "said": "; ".join(gamechanges.lines_of(what)), "read": [reading.part(line.removeprefix("- ")) for line in lines], "state": "game"})
