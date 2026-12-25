"""The workshop between the words and Blender: keeps each sculpture as the list of its steps, lets chisel.py do them in Blender, paints what comes back, looks what is wrong with it, and makes a thing
for the game of it. A sculpture is made anew from its steps each time: so undo is one step less, and nothing is lost if Blender ends."""
import hashlib
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw

import allowed
import blender
import furniture
import glb
import hakbox
import maker
import modelbook
import modelbox
import naming
import paintbox
import palette
import shapebox
import steps as words
import workshop
from mender import across
from shelf import Maker, Thing, bench

CHISEL = Path(__file__).with_name("chisel.py")
MOST = 60  # steps
TOLD = 8  # pieces that are told with their measures, the largest ones. A small model loses itself in more
TRIANGLES = 5000  # more than the game likes for one thing
SPOKEN = r"\b(?:the |my |a |an )?sculpt(?:ed|ure)(?: of| called| named)?\b"
BEFORE = {"left": (90, 4), "right": (-90, 4), "back": (180, 4), "front": (0, 4), "top": (0, 89), "under": (0, -89)}  # from where it is seen, as glb.angle wants it


# ---- what is kept of a sculpture ------------------------------------------------------------------------------------------------
def folder():
    return bench.data / "sculpting"


def key_of(name):
    key = re.sub(r"[^a-z0-9]+", "_", re.sub(r"^(?:the|a|an|my) ", "", str(name).lower().strip())).strip("_")[:40]
    if not key:
        raise ValueError('name: what it is called, such as "Black Chest"')
    return key


def kept(name):
    """{"title", "begin", "steps": [sentence]} or None"""
    try:
        return json.loads((folder() / f"{key_of(name)}.json").read_text("utf-8"))
    except (OSError, ValueError):
        return None


def keep(draft):
    folder().mkdir(parents=True, exist_ok=True)
    (folder() / f"{key_of(draft['title'])}.json").write_text(json.dumps(draft, ensure_ascii=False, indent=1), "utf-8")


def all_kept():
    """[title], the newest first"""
    some = sorted(folder().glob("*.json"), key=lambda path: -path.stat().st_mtime) if folder().is_dir() else []
    return [json.loads(path.read_text("utf-8"))["title"] for path in some]


PIECES = "lid", "door", "roof", "wheel", "handle", "head", "blade", "chimney"  # what a step may speak of although it isn't there
NOTHING = "nothing", "new", "anew", "empty", "none"


# ---- what it begins with -----------------------------------------------------------------------------------------------------------
def beginning(text):
    """[glb.Part] of a file of the user's, a sculpture, a placeable of the module, its haks or the game, a model of the game, or a shape that make_thing knows. Each part has the name of its piece"""
    text = str(text).strip()
    if text.lower().endswith((".glb", ".gltf")):
        if not (path := allowed.file(text)):
            raise ValueError(f"begin: there is no file {text!r}. A name alone means the folder workspace of the project")
        parts = modelbox.read(path)
    else:
        parts = of_thing(text) or from_words(text)
    many = sum(len(p.faces) for p in parts)
    if many > 4 * TRIANGLES:
        raise ValueError(f"begin: {text!r} has {many} triangles, too many to go on with. {4 * TRIANGLES} are the most")
    if getattr(parts, "named", False):
        return parts
    names, seen = {}, {}
    for part in parts:  # the game's models have one name for all: then each picture is a piece
        key = part.name if len({p.name for p in parts}) > 1 else id(part.material)
        if key not in names:
            name = re.sub(r"[^a-z0-9]+", " ", part.name.lower()).strip() if isinstance(key, str) else "body" if not names else f"part{len(names) + 1}"
            seen[name] = seen.get(name, 0) + 1
            names[key] = name if seen[name] == 1 else f"{name}{seen[name]}"
        part.name = names[key]
    return parts


class Pieces(list):
    """[glb.Part] whose names are the pieces already"""
    named = True


def like_of(text):
    """What of the game or the module is called so (by its name, its blueprint or its model), as modelbook.Like, or None"""
    own, haks, name = bench.own_files(), tuple(bench.module_haks()), re.sub(r"^(?:the|an?|my) ", "", str(text).lower().strip())
    for kind in ("placeable", "item"):
        if row := next((r for r in palette.rows(kind, own, haks) if name == r["resref"].lower()), None):
            return modelbook.Like(str(row["path"][-1]), row["resref"], kind, modelbook.models_of(kind, row["resref"], own, haks))
    if re.fullmatch(r"\w{3,16}", name) and f"{name}.mdl" in modelbox.game():
        return modelbook.Like(name, name, "model", (name,))
    return next((like for like in modelbook.closest(name, own, haks, 1) if like.name.lower() == name), None)


def of_thing(text):
    """What is called so in the game or the module, each piece with its name, or None"""
    like = like_of(text)
    return Pieces(modelbook.parts(like.models, tuple(bench.module_haks()))) or None if like else None


# ---- the game's own things as a reference --------------------------------------------------------------------------------------------
def builds(lines):
    """Whether the first step stands something new on empty ground. If not, the steps are about something that is there, and that has to come from somewhere"""
    if not lines:
        return False
    try:
        step, unused = words.understood(lines[0], [])
    except ValueError:
        return False
    return step["do"] == "add" and not step.get("to") and (step["name"] == "body" or bool(re.search(r"\d", lines[0]))) and not re.search(r"\b(?:on|onto|into|in|to|around|over|across|through) (?:the|its|top)\b", lines[0].lower())


def nearest(title, lines):
    """The things of the game that are nearest to a wish, first the one that has the pieces of which the steps speak: a statue with a head of its own, if that is to come off"""
    haks = tuple(bench.module_haks())
    likes = modelbook.closest(title, bench.own_files(), haks, 8)
    said = " ".join(lines).lower()
    has = lambda like: sum(bool(re.search(rf"\b{re.escape(piece[0])}\b", said)) for piece in modelbook.whole(like.models, haks)["pieces"] if piece[0] != "body")
    return sorted(likes, key=lambda like: -has(like))


def made_of(title, lines):
    """The step that gives what was begun with the material of the wish: "Black Iron Chest" is of black iron, if no step paints all of it"""
    if any(re.match(r"(?:paint|colou?r|cover|make) (?:everything|all|it|the whole)\b", line.lower()) for line in lines):
        return []
    head = modelbook.head_of(title).split()
    look = " ".join(head[:-1])
    return [f"paint everything {look}"] if look and paintbox.materials_in(look) else []


def begun_with(title, lines):
    """-> (what a sculpture begins with that nobody named, the steps, [what to say]): the nearest thing of the game with the material of the wish, or "" if it is built from the ground up"""
    if builds(lines):
        return "", lines, []
    likes = nearest(title, lines)
    if not likes:
        return "", lines, []
    haks, best = tuple(bench.module_haks()), likes[0]
    more = made_of(title, lines)
    names = [piece[0] for piece in modelbook.whole(best.models, haks)["pieces"]]
    if "lid" in names and not any(re.search(r"\bopens?\b", line.lower()) for line in lines):
        more, lines = more, [*lines, "the lid opens at the back"]
    others = [f"{like.name} ({like.code})" for like in likes[1:4]]
    size, tall = modelbook.whole(best.models, haks), []
    for name, many, low, high, *_ in size["pieces"] if re.search(r"\b(?:cart|wagon|carriage|chariot|coach)s?\b", title.lower()) else ():
        if name.startswith("post") and many == 2 and name not in " ".join(lines).lower() and high[2] > size["low"] + size["size"][2] - 0.1:
            tall.append(f"Its two shafts ({name}) stand upright, {high[2] - low[2]:.1f} m high, as in the original. To lay them down: \"tilt the {name} 80 degrees to the front\".")
    return best.code, [*more, *lines], [f"Begun with {best.name} of the game (blueprint {best.code}), the nearest to it, as a start: change of it what the wish wants otherwise."
                                        + (f" Also near: {', '.join(others)}: begin=\"{likes[1].code}\" takes that one." if others else "") + ' begin="nothing" builds it from the ground up.', *tall]


def compared(title, pieces):
    """What is odd about its size beside such things of the game, as a question, or "": the wish decides"""
    likes = modelbook.closest(title, bench.own_files(), haks := tuple(bench.module_haks()), 1)
    if not likes:
        return ""
    long = max(max(p["high"][i] for p in pieces) - min(p["low"][i] for p in pieces) for i in range(3))
    usual = modelbook.usual(likes[0], bench.own_files(), haks)
    least, most = usual[0] if usual else [max(modelbook.whole(likes[0].models, haks)["size"])] * 2
    if 0.6 * least <= long <= 1.6 * most:
        return ""
    noun = modelbook.head_of(title).split()[-1]
    return f"Its longest side is {long:.2f} m, and that of a {noun} in the game {f'{least:.1f} to {most:.1f}' if most - least > 0.1 else f'about {most:.1f}'} m. If that isn't meant: \"make everything {(least if long < least else most) / long:.1f} times larger\"."


def from_words(text):
    try:
        return maker.made(text, code="begin")[0]
    except ValueError as err:
        raise ValueError(f"begin: {text!r} is no placeable of the module or the game, no .glb file, and make_thing knows no such shape. Leave begin empty to start with nothing. {str(err)[:160]}") from None


# ---- Blender --------------------------------------------------------------------------------------------------------------------------
class NotDone(ValueError):
    def __init__(self, number, why):
        super().__init__(why)
        self.number = number


FIGURES = r"\b(statue|skeleton|skull|gargoyle|angel|lion|dragon|horse|animal|person|knight|head|torso)s?\b"


def asked(own, call, *given):
    """Calls a function of chisel.py in Blender -> what it gives back"""
    said = own.python(f"{CHISEL.read_text('utf-8')}\n\nprint('@@' + json.dumps({call}(*json.loads({json.dumps(json.dumps(given))}))) + '@@')")
    found = re.search(r"@@(.*)@@", said, re.S)
    if not found:
        raise ValueError(f"Blender gave no result: {said[:300]}")
    return json.loads(found[1])


def carved(todo, start=None):
    """Does the steps in Blender -> ([glb.Part], {"pieces": ..., "loose": ...}). What was done once is taken from the folder. NotDone with the number of the step that can't be done"""
    looks, plain = [], []
    for step in todo:
        step = {k: v for k, v in step.items() if v is not None}
        if step.get("look"):
            if step["look"] not in looks:
                looks.append(step["look"])
            step["look"] = f"look{looks.index(step['look'])}"
        plain.append(step)
    key = hashlib.sha256((CHISEL.read_text("utf-8") + json.dumps(plain) + (start_key(start) if start else "")).encode()).hexdigest()[:20]
    made, model = folder() / "made", folder() / "made" / f"{key}.glb"
    note = model.with_suffix(".json")
    if not (model.is_file() and note.is_file()):
        made.mkdir(parents=True, exist_ok=True)
        for old in sorted(made.glob("*.*"), key=lambda path: -path.stat().st_mtime)[60:]:
            old.unlink(missing_ok=True)
        with blender.at_work("sculpts") as own:
            asked(own, "emptied")
            if start:
                source = made / f"{key}_begin.glb"
                glb.write(source, start)
                own.call("file", action="import", path=str(source))
                asked(own, "begun")
            result = asked(own, "work", plain)
            if "wrong" in result:
                raise NotDone(result["step"], result["wrong"])
            if result["pieces"]:
                own.call("file", action="export", path=str(model), options={"export_apply": True})
        if not result["pieces"]:
            raise NotDone(len(todo) - 1, "nothing would be left of the sculpture")
        note.write_text(json.dumps(result), "utf-8")
    parts = glb.read(model)
    for part in parts:
        if found := re.fullmatch(r"look(\d+)(?:\.\d+)?", part.material.name):
            part.look = looks[int(found[1])]
        else:
            part.look = None
    return parts, json.loads(note.read_text("utf-8"))


def start_key(parts):
    return hashlib.sha256(repr([(p.name, p.material.name, len(p.faces), [tuple(round(v, 3) for v in s) for s in p.spots[:200]]) for p in parts]).encode()).hexdigest()


# ---- paint ------------------------------------------------------------------------------------------------------------------------------
def look_of(text, unit=0.25):
    """What a piece is made of, from words: "black iron with studs, frame" """
    main, _, marks = text.partition(" with ")
    stuff = paintbox.stuff(main)
    patterns = tuple(paintbox.patterns_in(marks)) if marks else ()
    trim = paintbox.TRIMS.get(stuff.kind)
    return shapebox.Look(stuff, patterns, paintbox.stuff(trim) if trim and patterns else None, unit)


def charts(spots, faces, wide=50):
    """[[numbers of faces]]: pieces of the surface that look about the same way and hang together, so that a picture lies on each without being pulled"""
    key = [tuple(round(v, 4) for v in p) for p in spots]
    ways, large, edges = [], [], {}
    for n, face in enumerate(faces):
        way = across(*(spots[i] for i in face))
        large.append(math.hypot(*way))
        ways.append(glb.unit(way) if large[-1] > 1e-14 else (0.0, 0.0, 0.0))
        for a, b in ((0, 1), (1, 2), (2, 0)):
            edges.setdefault(tuple(sorted((key[face[a]], key[face[b]]))), []).append(n)
    beside = [[] for _ in faces]
    for some in edges.values():
        for a in some:
            beside[a] += [b for b in some if b != a]
    free, out, least = set(range(len(faces))), [], math.cos(math.radians(wide))
    for first in sorted(free, key=lambda n: -large[n]):
        if first not in free:
            continue
        chart, todo, way = [], [first], ways[first]
        while todo:
            n = todo.pop()
            if n not in free or sum(a * b for a, b in zip(ways[n], way)) < least and large[n] > 1e-14:
                continue
            free.discard(n)
            chart.append(n)
            todo += [m for m in beside[n] if m in free]
        out.append(chart)
    return out, ways, beside


def laid_flat(spots, way):
    """Where to look at a chart from: -> (right, up) so that it lies upright, or along its longest side where that saves much room"""
    up = (0.0, 0.0, 1.0) if abs(way[2]) < 0.8 else (0.0, 1.0, 0.0)
    right = glb.unit(shapebox.cross(up, way))
    up = shapebox.cross(way, right)
    flat = [(sum(a * b for a, b in zip(p, right)), sum(a * b for a, b in zip(p, up))) for p in spots]

    def room(t):
        c, s = math.cos(t), math.sin(t)
        us, vs = [u * c + v * s for u, v in flat], [v * c - u * s for u, v in flat]
        return (max(us) - min(us)) * (max(vs) - min(vs))
    best = min((math.radians(d) for d in range(-85, 90, 5)), key=room)
    if room(best) < 0.8 * room(0.0):
        c, s = math.cos(best), math.sin(best)
        right, up = tuple(c * a + s * b for a, b in zip(right, up)), tuple(c * b - s * a for a, b in zip(right, up))
    return right, up


def painted(parts, code):
    """The parts with their materials painted, all in one picture with the shadows of their corners. What brought its own pictures keeps them"""
    builder, out, known = shapebox.Builder(None, None), [], {}
    for part in parts:
        faces, look = part.faces, part.look
        if look is None and part.material.picture is not None:
            own = [f for f in faces if abs((part.laid[f[1]][0] - part.laid[f[0]][0]) * (part.laid[f[2]][1] - part.laid[f[0]][1])
                                           - (part.laid[f[2]][0] - part.laid[f[0]][0]) * (part.laid[f[1]][1] - part.laid[f[0]][1])) > 1e-9]
            if own:
                old = part.like(part.spots, part.normals, part.laid, own)
                out.append(old)
            faces = [f for f in faces if f not in {*own}]
            if not faces:
                continue
            here = known.setdefault(id(part.material), shapebox.Look(paintbox.Stuff(part.material.name, part.material.picture.convert("RGB"), 1.0, "stone")))
        elif look is None:
            here = known.setdefault(id(part.material), shapebox.Look(paintbox.Stuff("plain", part.material.image().convert("RGB"), 1.0, "stone")))
        else:
            here = known.setdefault(look, look_of(look))
        some, ways, beside = charts(part.spots, faces)
        for chart in some:
            way = glb.unit(tuple(sum(across(*(part.spots[i] for i in faces[n]))[k] for n in chart) for k in range(3)))
            if not any(way):
                continue
            corners = [part.spots[i] for n in chart for i in faces[n]]
            right, up = laid_flat(corners, way)
            us, vs = ([sum(a * b for a, b in zip(p, axis)) for p in corners] for axis in (right, up))
            left, low, wide, high = min(us), min(vs), max(us) - min(us), max(vs) - min(vs)
            wide, high = max(wide, 0.002), max(high, 0.002)
            inside = {*chart}
            much = sum(math.hypot(*across(*(part.spots[i] for i in faces[n]))) / 2 for n in chart)
            hard = all(sum(a * b for a, b in zip(ways[n], ways[m])) < 0.8 for n in chart for m in beside[n] if m not in inside)
            side = "top" if way[2] > 0.7 else "under" if way[2] < -0.7 else ""
            field = shapebox.Field(round(wide, 4), round(high, 4), here, False, hard and much > 0.85 * wide * high, side)
            for n in chart:
                rows = [(part.spots[i], part.normals[i] if any(part.normals[i]) else ways[n], (sum(a * b for a, b in zip(part.spots[i], right)) - left, sum(a * b for a, b in zip(part.spots[i], up)) - low))
                        for i in faces[n]]
                builder.faces.append((part.name, field, rows))
    if builder.faces:
        large = sum((f.wide + 0.05) * (f.high + 0.05) for f in {field for _, field, _ in builder.faces}) > 20
        out = [*shapebox.finished(builder, code, most=2048 if large else 1024), *out]
    return out


# ---- movements ----------------------------------------------------------------------------------------------------------------------------
def movements(todo, pieces):
    """What modelbox.placeable takes, of "the lid opens at the back" and "the wheel turns". What stands on such a piece goes along with it"""
    boxes, on = {p["name"].lower(): p for p in pieces}, {}
    for step in todo:
        if step["do"] in ("add", "move") and step.get("to") and step.get("rel"):
            on[step.get("name") or step["piece"]] = step["to"]
    out, hinges = {}, {}

    def along(name):
        some, new = [name], [name]
        while new:
            new = [one for one, below in on.items() if below in new and one not in some]
            some += new
        return [one for one in some if one.lower() in boxes]
    for step in todo:
        if step["do"] not in ("hinge", "spin"):
            continue
        name = str(step.get("piece") or "").lower()
        if name not in boxes:
            raise ValueError(f"there is no piece {step.get('piece')!r} that could move. The pieces are: {', '.join(boxes)}")
        low, high, side = boxes[name]["low"], boxes[name]["high"], step.get("side")
        size, middle, much = [b - a for a, b in zip(low, high)], [(a + b) / 2 for a, b in zip(low, high)], step.get("degrees", 100)
        if step["do"] == "spin":
            axis = "xyz".index(step["axis"]) if step.get("axis") else min(range(3), key=lambda i: size[i])
            turn, spot, word, seconds = [360 if i == axis else 0 for i in range(3)], middle, "idle", step.get("seconds", 8.0)
        else:
            word, seconds, spot = "open", 0.8, [middle[0], middle[1], low[2]]
            if side in ("left", "right") and size[2] > 1.2 * size[1]:  # a door: it opens to the front
                spot[0], turn = (low[0], [0, 0, -much]) if side == "left" else (high[0], [0, 0, much])
            else:
                axis, end, turn = {"back": (1, high[1], [-much, 0, 0]), "front": (1, low[1], [much, 0, 0]), "left": (0, low[0], [0, -much, 0]), "right": (0, high[0], [0, much, 0])}.get(side, (1, high[1], [-much, 0, 0]))
                spot[axis] = end
        whole = out.setdefault(word, {"seconds": seconds, "parts": {}})
        for one in along(name):
            real = boxes[one.lower()]["name"]
            whole["parts"][real], hinges[real] = turn, [round(v, 4) for v in spot]
    return {**out, "hinges": hinges} if out else None


# ---- all of it ------------------------------------------------------------------------------------------------------------------------------
class Work:
    """A sculpture as it is now"""
    def __init__(self, draft):
        self.draft, self.title = draft, draft["title"]
        self.start = beginning(draft["begin"]) if draft.get("begin") else None
        self.names = [*dict.fromkeys(p.name for p in self.start or ())]
        self.todo, self.unused, self.told = [], [], []
        self.parts, self.found = None, {"pieces": [], "loose": []}
        self.own = {furniture.one_of(w) for w in re.findall(r"[a-z]+", f"{self.title} {draft.get('begin') or ''}".lower())}  # "twist the pillar", and it is a pillar

    def read(self, lines):
        """Understands the steps, one after the other -> (how many were understood, why the next was not)"""
        for n, line in enumerate(lines):
            try:
                step, unused = words.understood(self.about_all(line), self.names)
                if step["do"] == "undo":
                    raise ValueError("undo stands alone, as the first step")
                if step["do"] in ("add", "paint"):
                    self.dressed(step)
                self.names = words.named_after(step, self.names)
            except ValueError as err:
                return n, str(err)
            self.todo.append(step)
            if unused := [w for w in unused if furniture.one_of(w) not in self.own]:
                self.unused.append((n, unused))
        return len(lines), ""

    def about_all(self, line):
        """"twist the pillar", and the pillar has pieces of its own: then all of it is meant"""
        head = modelbook.head_of(self.title).split()
        nouns = [noun for many in (2, 1) if (noun := " ".join(head[-many:])) and not any(noun in (name, f"{name}s") for name in self.names)] if self.start else []
        return re.sub(rf"(?i)\b(?:the|its|my|this) (?:whole )?(?:{'|'.join(map(re.escape, nouns))})\b(?! ?\d)", "everything", line) if nouns else line

    def dressed(self, step):
        """A piece of which nobody says what it is made of is of the same as what it is put to"""
        look = {s["name"]: s["look"] for s in self.todo if s["do"] == "add"} | {s["piece"]: s["look"] for s in self.todo if s["do"] == "paint"}
        near = look.get(step.get("piece") or step.get("to")) or look.get("all") or next(reversed(look.values()), "") or ("stone" if self.start is None else "oak")
        if not step["look"]:
            step["look"] = near
            self.told.append(f"{step['name']} is of {near}, for no material was named.")
        elif not paintbox.materials_in(step["look"]) and paintbox.only_color(step["look"]):
            step["look"] += " light" if re.search(r"\b(?:glow|shin|bright)", step["look"]) else f" {maker.plain_kind(near.partition(' with ')[0])}"

    def carve(self):
        self.parts, self.found = carved([s for s in self.todo if s["do"] not in ("hinge", "spin")], self.start)
        return self

    def paint(self, code="sculpture"):
        return painted(self.parts, code)

    def moves(self):
        return movements(self.todo, self.found["pieces"])

    def faults(self):
        """What is wrong with it, each with what to do"""
        out, pieces = [], self.found["pieces"]
        low, high = [min(p["low"][i] for p in pieces) for i in range(3)], [max(p["high"][i] for p in pieces) for i in range(3)]
        for name in self.found["loose"]:
            out.append(f"{name} floats: a part of it touches nothing. Move it to what holds it: \"move the {name} on top of the {max((p for p in pieces if p['name'] not in self.found['loose']), key=lambda p: math.prod(b - a + 0.01 for a, b in zip(p['low'], p['high'])), default={'name': 'body'})['name']}\".")
        if low[2] > 0.02 and not self.found["loose"]:
            out.append(f"It hangs {low[2]:.2f} m above the ground: \"move everything {low[2]:.2f} m down\".")
        if low[2] < -0.02:
            out.append(f"It goes {-low[2]:.2f} m into the ground: \"move everything {-low[2]:.2f} m up\".")
        many = sum(p["faces"] for p in pieces)
        if many > TRIANGLES:
            most = max(pieces, key=lambda p: p["faces"])
            out.append(f"{many} triangles are too many for the game, {TRIANGLES} are the most: {most['name']} has {most['faces']}. \"simplify the {most['name']} to {max(200, int(most['faces'] * TRIANGLES / many * 0.7))} triangles\".")
        size = max(b - a for a, b in zip(low, high))
        if size > 12:
            out.append(f"It is {size:.1f} m large, more than a tile of an area (10 m). \"make everything 0.5 times larger\" if that isn't meant.")
        if size < 0.12:
            out.append(f"It is only {size * 100:.0f} cm large, and in the game nobody sees it. Sizes are in meters.")
        for p in pieces:
            if p["open"] and p["faces"] > 1 and not self.start:
                out.append(f"{p['name']} has open edges: somebody sees through it from behind.")
        return out

    def said(self):
        """The pieces with their sizes and places"""
        pieces, looks = self.found["pieces"], {}
        for part in self.parts:
            looks.setdefault(part.name, []).append(part.look or "its own picture")
        low, high = [min(p["low"][i] for p in pieces) for i in range(3)], [max(p["high"][i] for p in pieces) for i in range(3)]
        out = [f"{self.title}: {' x '.join(f'{b - a:.2f}' for a, b in zip(low, high))} m (wide, deep, high), {sum(p['faces'] for p in pieces)} triangles. Its pieces:"]
        large = sorted(pieces, key=lambda p: -math.prod(b - a + 0.01 for a, b in zip(p["low"], p["high"])))[:TOLD]
        new = {s["name"] for s in self.todo if s["do"] == "add"}
        for p in pieces:
            if p not in large and p["name"] not in new:
                continue
            middle = [(a + b) / 2 for a, b in zip(p["low"], p["high"])]
            out.append(f"- {p['name']}: {' x '.join(f'{b - a:.2f}' for a, b in zip(p['low'], p['high']))} m, its middle at x {middle[0]:.2f}, y {middle[1]:.2f}, from z {p['low'][2]:.2f} to {p['high'][2]:.2f}, "
                       f"{' and '.join(dict.fromkeys(looks.get(p['name'], ['nothing'])))}")
        if rest := [p["name"] for p in pieces if p not in large and p["name"] not in new]:
            out.append(f"- and smaller: {', '.join(rest)}")
        return out


def picture_of(parts, title, look_at="", pieces=(), side=360):
    """From the front with a person beside it, from behind, and from above or as somebody asks"""
    shown = [(workshop.beside(parts), (-32, 18), title), (parts, (148, 18), "from behind"), (parts, (-20, 55), "from above")]
    asked = str(look_at or "").lower()
    if view := next((words.SIDES[w] for w in re.findall(r"[a-z]+", asked) if w in words.SIDES), None):
        shown[2] = parts, BEFORE[view], f"from {'below' if view == 'under' else 'above' if view == 'top' else 'the ' + view}"
    if name := next((p["name"] for p in pieces if re.search(rf"\b{re.escape(p['name'].lower())}\b", asked)), None):
        shown[1 if view else 2] = [p for p in parts if p.name == name], BEFORE.get(view, (-32, 18)), f"only the {name}"
    page = Image.new("RGB", (side * 3, side + 16), "#20242e")
    pen = ImageDraw.Draw(page)
    for n, (some, view, text) in enumerate(shown):
        if some:
            page.paste(glb.draw(some, (side - 6, side - 6), glb.angle(*view), back="#343a48", even=True), (n * side + 3, 3))
        pen.text((n * side + 6, side), text[:50], fill="#ffffff")
    return page


def looked_up(title):
    """begin="?": the nearest things of the game with their measures and one picture"""
    haks = tuple(bench.module_haks())
    if not (likes := modelbook.closest(title, bench.own_files(), haks)):
        raise ValueError(f"The game has nothing that is called like {modelbook.head_of(title)!r}. Say another word for it, or build it: steps=[\"add a box called body, 1 x 0.6 x 0.5 m, oak\"]")
    return "\n".join([*(f"- {modelbook.told(like, haks)}" for like in likes), f"Begin with one: sculpt({title!r}, begin=\"{likes[0].code}\", steps=[what shall be different])."]), modelbook.page(likes, haks)


def again(lines, before):
    """Whether steps build the body that is there already. Somebody has the same wish on another day, and two bodies in one another are wanted by nobody"""
    body = r"^add .*\b(?:called|named) (?:the )?body\b"
    return any(re.search(body, line, re.I) for line in lines[:1]) and any(re.search(body, line, re.I) for line in before) and lines[0] != before[-1]


def onward(title):
    """The very next calls. A small model said "looks good" here and asked the user for the name of the module, and nothing stood anywhere"""
    first = "" if bench.open_now() else "No module is open: if the user named none, open_module(\"my_module\", create=true) makes one. "
    return (f"Right? Then go on now, without a question to the user. {first}The place that the wish names is an area: new_area, unless it is there. "
            f"Bring it there, and only so: make_thing(\"sculpted {title}\", area=\"NAME OF THE AREA\").")


def sculpted(name, lines, begin="", look_at=""):
    """What the tool sculpt does -> (what to say, a picture or None)"""
    title, lines, said = " ".join(str(name or begin).split()), words.lines_of(lines), []
    if not title:
        raise ValueError('name: how the thing is called, such as "Iron Chest". Give it with each call')
    if begin and title.lower() == " ".join(str(begin).split()).lower() and lines and re.search(r"\b(?:called|named) (?:the )?body\b", lines[0], re.I):  # it is built from nothing, and begin only says its name once more
        begin = "nothing"
    if not name and re.fullmatch(r"[A-Za-z' -]+", str(begin)) and str(begin).lower() not in NOTHING and (builds(lines) or nearest(title, lines)):  # a small model says only once how it is called, and says it here
        begin = ""
    draft = kept(title)
    if str(begin).strip() == "?":
        return looked_up(title)
    if not begin and not draft:
        begin, lines, more = begun_with(title, lines)
        said += more
    elif draft and not begin and draft["steps"] and again(lines, draft["steps"]):
        said.append(f"Begun anew: a {title} of before had a body, too, and these steps build one. To go on with a sculpture give only the new steps.")
        begin = "nothing"
    elif draft and draft["steps"] and not begin:
        said.append(f"This goes on with the {title} of before ({len(draft['steps'])} steps). begin=\"nothing\" or another name starts anew.")
    if begin:
        draft = {"title": title, "begin": "" if str(begin).lower() in NOTHING else str(begin), "steps": []}
    elif not draft:
        draft = {"title": title, "begin": "", "steps": []}
    title = draft["title"]
    if lines and (gone := re.match(r"(?:please )?undo\b", lines[0], re.I)):
        many = words.back(words.Text(lines[0], []))["many"]
        if not draft["steps"]:
            raise ValueError("There is no step to undo")
        gone, draft["steps"], lines = draft["steps"][-many:], draft["steps"][:-many], lines[1:]
        said.append(f"Undone: {'; '.join(gone)}.")
    if len(draft["steps"]) + len(lines) > MOST:
        raise ValueError(f"{MOST} steps are the most for one sculpture. Make it of fewer pieces")
    if lines and not (draft["begin"] or draft["steps"]) and (figure := re.search(FIGURES, f"{title} {' '.join(lines)}".lower())):
        kind = figure[1] if figure[1] not in ("head", "torso") else "statue"
        said.append(f'A figure can\'t be built of such steps. If the wish is a {kind} of the game that is changed, begin with it: sculpt("{title}", begin="{kind.capitalize()}", steps=["cut off the top 0.4 m of everything"]).')
    elif lines and not (draft["begin"] or draft["steps"]) and (likes := nearest(title, lines)):
        said.append(f"For its proportions, of the game: {modelbook.told(likes[0], tuple(bench.module_haks()))}. begin=\"{likes[0].code}\" goes on from that one instead.")
    if not (lines or draft["steps"] or draft["begin"]):
        raise ValueError('steps: say what to do, one sentence for each, such as ["add a box called body, 1 x 0.6 x 0.5 m, black iron", "add a lattice on top of the body, rusty iron"]')
    before, work, wrong = draft["steps"], Work(draft), ""
    work.read(before)
    first, work.unused, work.told = len(work.todo), [], []
    good, why = work.read(lines)
    if not (work.todo or work.start):
        raise ValueError(f"Not done: {lines[good]!r}: {why}. Nothing was made")
    while True:
        try:
            work.carve()
            work.moves()
            break
        except NotDone as err:
            real = [n for n, s in enumerate(work.todo) if s["do"] not in ("hinge", "spin")]
            number = real[err.number] if real else 0
            why = str(err)
        except ValueError as err:
            if isinstance(err, blender.Stopped) or not work.todo or work.todo[-1]["do"] not in ("hinge", "spin"):
                raise
            number, why = len(work.todo) - 1, str(err)
        if number < first or not lines:
            raise ValueError(f"Step {number + 1} of what was there already can't be done any more: {why}. Nothing was changed. \"undo\" takes the last step back")
        good = number - first
        work = Work(draft)
        work.read(before)
        work.unused, work.told = [], []
        work.read(lines[:good])
        if not (work.todo or work.start):
            raise ValueError(f"Not done: {lines[good]!r}: {why}. Nothing was made")
    if good < len(lines):
        rest = lines[good + 1:]
        wrong = f"NOT DONE: {lines[good]!r}: {why}." + (f" The {len(rest)} after it weren't tried: say it another way, and give them again behind it." if rest else " Say it another way.")
    draft["steps"] = [*before, *lines[:good]]
    keep(draft)
    said += [wrong] * bool(wrong) + work.said() + work.told + work.found.get("told", [])
    if lines and lines[:good] and len(before) >= good and before[-good:] == lines[:good]:
        said.append("That is the same step as before. If the picture is still not right, say it another way, or take it back with \"undo\".")
    said += [f"In {lines[n]!r} I did not use: {', '.join(unused)}." for n, unused in work.unused]
    if missing := list(dict.fromkeys(word for _, unused in work.unused for word in unused if word in PIECES and word not in {p["name"] for p in work.found["pieces"]})):  # "on top of the lid" of a box without one
        said.append(f"LOOK: It has no {' and no '.join(missing)}. \"add a {missing[0]} on top of the body\" gives it one, and begin=\"?\" shows what the game has with one.")
    said += [f"LOOK: {line}" for line in work.faults()]
    if odd := compared(title, work.found["pieces"]):
        said.append(f"LOOK: {odd}")
    if moves := work.moves():
        said.append("It moves: " + "; ".join(f"{', '.join(spec['parts'])} ({word})" for word, spec in moves.items() if word != "hinges") + ".")
    parts = work.paint()
    said.append(f"Look at the picture: is it what was wanted? If not, sculpt again with name={title!r} and only the new steps (\"undo\" takes the last one back). "
                f"{onward(title)}")
    return "\n".join(said), picture_of(parts, title, look_at, work.found["pieces"])


# ---- into the game ------------------------------------------------------------------------------------------------------------------------------
def meant(name, sentence):
    """Which sculpture a sentence for make_thing means, or None"""
    said = str(sentence).lower().strip(" .")
    called = re.sub(SPOKEN, " ", said)
    for title in all_kept():
        plain = key_of(title).replace("_", " ")
        words_ = re.sub(r"[^a-z0-9]+", " ", called).strip()
        if re.search(SPOKEN, said) and re.search(rf"(?:^| ){re.escape(plain)}s?(?: |$)", words_) or re.sub(r"^(?:the|an?|my) ", "", words_) == plain or name and key_of(name) == key_of(title) and re.search(SPOKEN, said):
            return title
    return None


def claims(name, sentence, own):
    return bool(folder().is_dir() and meant(name, naming.how_many(sentence)[1]))


def all_made(rows, tools):
    """shelf.Maker.made"""
    files, out, there = {}, [], workshop.those_in(tools.hak)
    names = modelbox.taken(tools.hak, tools.haks) - {f for f in hakbox.files_of(hakbox.hak_path(tools.hak), missing=())}
    place = bench.data / "for_blender" / "things"
    place.mkdir(parents=True, exist_ok=True)
    for n, (name, sentence) in enumerate(rows):
        many, one = naming.how_many(sentence)
        title = meant(name, one)
        work, comment = Work(kept(title)), f"sculpted {title}"
        work.read(work.draft["steps"])
        work.carve()
        same = next((code for code, (_, before) in there.items() if before.strip().lower() == comment.lower()), None)
        code = same or naming.named(name or title, comment, True, there, names)[0]
        parts, moves = work.paint(code), work.moves()
        if work.draft.get("code") != code:
            keep(work.draft | {"code": code})
        path = place / f"{code}.glb"
        glb.write(path, parts)
        use = tools.look.get("use") or ("container" if moves and "open" in moves or re.search(r"\b(?:container|chest|crate|coffer|casket|trunk|loot)\b", f"{sentence} {title}".lower()) else "usable" if re.search(r"\busable\b", sentence) else "static")
        solid = tools.look.get("solid")
        cells = workshop.light_of(parts, tools.table("lightcolor"))
        more, said, seen, film = modelbox.placeable(code, name or title, path, None, True if solid is None else solid, use, tools.haks, tools.table("placeables"), cells, moves, None, tools.table, comment=comment)
        files |= more
        there[code] = name or title, comment
        low, high = glb.box(parts)
        size = [b - a for a, b in zip(low, high)]
        faults = [f"LOOK: {line}" for line in work.faults()]
        kinds = {"static": "scenery", "usable": "usable", "container": "a container"}[use]
        told = " ".join([f"{'Changed' if same else 'Made'} {name or title!r}, blueprint {code}, {kinds}, {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} m, sculpted in {len(work.draft['steps'])} steps.",
                         *([] if tools.trying else [s for s in said if not s.startswith("Repaired:")]), *faults])
        out.append(Thing(n, code, name or title, not same, told, workshop.picture_of([workshop.Made(code, name or title, comment, seen, size, use, [], [], None, path, True)]) if not n and tools.pictures else None,
                         many, "placeable", max(size[:2]) / 2 + 0.1, film, f"To change it: sculpt with name={title!r} and new steps, then make_thing(\"sculpted {title}\") again."))
    return files, {}, out


MAKER = Maker(claims, all_made)
