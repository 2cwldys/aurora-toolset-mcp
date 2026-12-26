"""The tags that the user sets on the page for the phone. That page can't reach this computer: its own store on claude.ai, or the user's paste into the chat, brings them as lines of text.
Phone tags scene-1 | #4 Throne {make it darker} [day.12.512.433 35.2,14.1,0.9] | #5 removed
In the square brackets: which sheet, which of its pictures, where in it (0 to 9999, from the left and from above), and the point in the area in meters. Without them it is only new words for a number that
was there already. The words stand in braces, for quotes change on their way: JSON masks them, and a phone bends them.
What the user only wants to see comes the same way: Phone wishes | {the creature Ann (ann.utc)} 1766650000123 | {preview 45} 1766650009456. The number is when they asked. It is never a yes to anything.
And what they cross out of the list of what they asked for: Phone leaves out scene-1 | {a dog} 1766650000123"""
import json
import re
from pathlib import Path
from typing import NamedTuple

import flags
from stage import keep

HEAD = re.compile(r"Phone tags ([\w-]{1,60})(?=\s*\|)", re.A)
NUMBER = r"(-?\d{1,5}(?:\.\d{1,3})?)"
ONE = re.compile(rf"\|\s*#(\d{{1,2}})\s+(removed\b|[^\"\[\]{{}}|\\]{{0,90}}?)\s*(?:\{{([^{{}}]*)\}}\s*)?(?:\[([a-z]\w{{0,20}})\.(\d{{1,3}})\.(\d{{1,4}})\.(\d{{1,4}})(?: {NUMBER},{NUMBER},{NUMBER})?\])?(?:(?<=[\]}}])|(?<=\}}\s)|(?<=removed)|(?=\s*(?:\||$|\\|\")))", re.M | re.A)
WISHES = re.compile(r"Phone wishes((?:\s*\|\s*\{[^{}]{1,200}\}\s*\d{8,15})+)", re.A)
WISH = re.compile(r"\{([^{}]+)\}\s*(\d+)", re.A)
OUTS = re.compile(r"Phone leaves out ([\w-]{1,60})((?:\s*\|\s*\{[^{}]{1,200}\}\s*\d{8,15})+)", re.A)
KEPT = 400  # lines that are remembered, so that one that was read twice changes nothing


class Tag(NamedTuple):
    scene: str
    number: int
    name: str  # what the page took it for
    words: str
    spot: tuple  # (sheet, picture, x, y) or ()
    at: tuple  # meters, or ()

    @property
    def gone(self):
        return self.name == "removed" and not self.words and not self.spot


def unmasked(text):
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda hit: chr(int(hit[1], 16)), str(text))


def wishes(text):
    """{when: what they want to see, as preview takes it} in the same text"""
    return {int(when): " ".join(words.replace("\\", "").split()) for line in WISHES.findall(unmasked(text)) for words, when in WISH.findall(line)}


def left_out(text):
    """{when: (the id of a scene, the words that they crossed out there)} in the same text"""
    return {int(when): (scene, " ".join(words.replace("\\", "").replace('"', "").split())) for scene, line in OUTS.findall(unmasked(text)) for words, when in WISH.findall(line)}


def read(text):
    """[Tag] in whatever the lines came with: a message of the user, or all that a list of the store says"""
    text = unmasked(text)
    heads, out = [*HEAD.finditer(text)], {}
    for head, end in zip(heads, [*(one.start() for one in heads[1:]), len(text)]):
        for n, name, words, sheet, picture, x, y, *at in ONE.findall(text[head.end():end]):
            if 0 < int(n):
                out[head[1], int(n)] = Tag(head[1], int(n), name.strip(), " ".join(words.replace("\\", "").split())[:flags.LONG], (sheet, int(picture), int(x) / 9999, int(y) / 9999) if sheet else (),
                                           tuple(map(float, at)) if at[0] else ())
    return [*out.values()]


def camera(entry, tag):
    """From where the user looked: what Album.put takes, or None if that preview isn't on the page any more"""
    sheets = {sheet["name"]: sheet for sheet in (entry or {}).get("sheets") or ()}
    if not tag.spot or not (sheet := sheets.get(tag.spot[0])):
        return None
    scan = sheets.get(sheet.get("scan"), {}).get("scan") if isinstance(sheet.get("scan"), str) else sheet.get("scan")
    name, picture, x, y = tag.spot
    if not isinstance(scan, dict) or len(eye := scan["eyes"][picture * 7:picture * 7 + 7]) < 7:
        return None
    pieces = [" ".join(piece) for piece, called in zip(entry.get("pieces") or (), entry.get("names") or ()) if called == tag.name]
    return {"n": tag.number, "name": tag.name, "pieces": pieces, "x": x, "y": y, "eye": eye, "open": scan["open"], "aspect": scan["aspect"], "move": sheet.get("move", ""), "part": picture / sheet["frames"],
            "light": sheet.get("light", "day"), "cut": bool(sheet.get("cut"))}


def newest(folder, scene, name):
    """(its id, the scene) of the latest picture of the same area or things: there the user's words count. A robe that was shown beside the king isn't the same as that robe alone"""
    own, names = scene.get("area") or scene.get("name"), lambda one: {thing.get("name") for thing in one.get("things") or ()}
    group = names(scene) if not scene.get("area") and len(names(scene)) > 1 else set()
    for path in sorted((Path(folder) / "scenes").glob("*.json"), key=lambda file: -file.stat().st_mtime)[:40] if own else ():
        try:
            other = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if own in (other.get("area"), other.get("name")) and group <= names(other):
            return path.stem, other
    return name, scene


class Kept:
    """The lines that were read already. Those of the store come again with each message, and a tag that the user has removed at the PC since then must not come back"""
    def __init__(self, folder):
        self.path = Path(folder) / "phonetags.json"
        try:
            self.lines = json.loads(self.path.read_text("utf-8"))
        except (OSError, ValueError):
            self.lines = {}

    def before(self, tag):
        """The same tag as it was read last, or None"""
        old = self.lines.get(f"{tag.scene} {tag.number}")
        return Tag(tag.scene, tag.number, old[0], old[1], tuple(old[2]), tuple(old[3])) if old else None

    def add(self, tags):
        for tag in tags:
            self.lines.pop(key := f"{tag.scene} {tag.number}", None)
            self.lines[key] = [tag.name, tag.words, tag.spot, tag.at]
        self.write()

    def fresh(self, asked):
        """Those wishes that nobody has read yet. From now on they count as read. asked: as wishes gives them"""
        new = {when: words for when, words in asked.items() if f"wish {when}" not in self.lines}
        self.lines |= {f"wish {when}": [words] for when, words in new.items()}
        if new:
            self.write()
        return new

    @property
    def heard(self):
        """When the wishes that were read were asked for: the page takes them from its list"""
        return [int(key[5:]) for key in self.lines if key.startswith("wish ")][-60:]

    def write(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        keep(self.path, json.dumps(dict([*self.lines.items()][-KEPT:]), ensure_ascii=False), same=False)


def put(folder, tags, entries, look):
    """Makes real flags of them. entries: {scene: that preview, as it is on the page}. look(scene, rows) -> what Album.put says -> ([(id of the scene, number)] of all that are there now, [what to tell])"""
    kept, there, said = Kept(folder), [], []
    for name in dict.fromkeys(tag.scene for tag in tags):
        mine = [(tag, old) for tag in tags if tag.scene == name and (old := kept.before(tag)) != tag]
        if not mine:
            continue
        numbers = ", ".join(str(tag.number) for tag, _ in mine)
        try:
            scene = json.loads(flags.file_of(folder, name).read_text("utf-8"))
        except (OSError, ValueError):
            said.append(f"Tag {numbers} was set on a preview that is gone. Ask the user to set it again on the newest one.")
            continue
        fresh = [tag for tag, old in mine if not tag.gone and tag.spot and not (old and (old.spot, old.at) == (tag.spot, tag.at))]
        wishes, made = {tag.number: wish for tag in fresh if (wish := camera(entries.get(name), tag))}, {}
        if wishes:
            try:
                made = {row["n"]: row for row in flags.clean([row for row in look(name, [*wishes.values()]) if row])}
            except RuntimeError as err:
                said.append(f"The page that knows exactly what is there did not answer ({err}), so of tag {', '.join(map(str, wishes))} only the place is known.")
        last, now = newest(folder, scene, name)
        for goal, about in ((name, scene), (last, now)) if last != name else ((name, scene),):  # the newest is written last, for the latest file counts
            rows = {row["n"]: row for row in about.get("flags") or ()}
            things = scene.get("things") or (), about.get("things") or ()
            for tag, _ in mine:
                old = rows.get(tag.number)
                if tag.gone:
                    if old and not old.get("auto"):
                        del rows[tag.number]
                elif tag in fresh:
                    row = made.get(tag.number) or (flags.clean([{"n": tag.number, "at": [*tag.at], "up": [0, 0, 1]}]) or [None])[0]
                    if not row:
                        said.extend([f"Where tag {tag.number} is can't be known any more. Ask the user to set it again."] * (goal == last))
                        continue
                    if old and old.get("auto") and goal == last:
                        said.append(f"Tag {tag.number} is the user's now. The number that stood on something else by itself is gone.")
                    rows[tag.number] = {**(flags.on_the_same(row, *things) if goal != name else row), "words": tag.words}
                elif old:
                    rows[tag.number] = {key: value for key, value in old.items() if key != "auto"} | {"words": tag.words}
                elif goal == last:
                    said.append(f"There is no tag {tag.number} any more. The user wrote \"{tag.words}\" on it.")
            if len(rows) > flags.MOST:  # those of the user stay
                rows = {row["n"]: row for row in sorted(rows.values(), key=lambda row: bool(row.get("auto")))[:flags.MOST]}
            flags.changed(folder, goal, flags=sorted(rows.values(), key=lambda row: row["n"]))
            if goal == last:
                there += [(goal, tag.number) for tag, _ in mine if tag.number in rows]
                gone = [str(tag.number) for tag, _ in mine if tag.gone]
                said += [f"The user has removed tag {', '.join(gone)}."] if gone else []
        kept.add([tag for tag, _ in mine])
    return there, said
