"""The workshop between the words and Blender: keeps each sculpture as the list of its steps, lets chisel.py do them in Blender, paints what comes back, looks what is wrong with it, and makes a thing
for the game of it. A sculpture is made anew from its steps each time: so undo is one step less, and nothing is lost if Blender ends."""
import hashlib
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw

import allowed
import begun
import blender
import dress
import furniture
import glb
import maker
import modelbook
import modelbox
import naming
import paintbox
import shapebox
import steps as words
import wish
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




# ---- what it begins with -----------------------------------------------------------------------------------------------------------
def beginning(text):
    """[glb.Part] of a file of the user's, a sculpture, a placeable of the module, its haks or the game, a model of the game, or a shape that make_thing knows. Each part has the name of its piece"""
    text = str(text).strip()
    if text.lower().endswith((".glb", ".gltf")):
        if not (path := allowed.file(text)):
            raise ValueError(f"begin: there is no file {text!r}. A name alone means the folder workspace of the project")
        parts = modelbox.read(path)
    else:
        parts = begun.of_thing(text) or from_words(text)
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


OF_ITSELF = {"candle": "wax", "crown": "gold", "flame": "glowing orange light", "cushion": "wine red cloth"}  # what such a thing is made of, if nobody says it
DARK = "#1a1613 stone"  # the inside of a crack
FIGURES = r"\b(statue|skeleton|skull|gargoyle|angel|lion|dragon|horse|animal|person|knight|head|torso)s?\b"
IN_THE_AIR = r"(?i)\b(?:fly|flies|flying|hover\w*|float\w*|hang\w*|soaring)\b"  # a statue that is meant to be up there


def asked(own, call, *given):
    """Calls a function of chisel.py in Blender -> what it gives back"""
    said = own.python(f"{CHISEL.read_text('utf-8')}\n\nprint('@@' + json.dumps({call}(*json.loads({json.dumps(json.dumps(given))}))) + '@@')")
    found = re.search(r"@@(.*)@@", said, re.S)
    if not found:
        raise ValueError(f"Blender gave no result: {said[:300]}")
    return json.loads(found[1])


def carved(todo, start=None, kinds=()):
    """Does the steps in Blender -> ([glb.Part], {"pieces": ..., "loose": ...}). What was done once is taken from the folder. NotDone with the number of the step that can't be done"""
    looks, plain = [], []
    for step in todo:
        step = {k: v for k, v in step.items() if v is not None}
        if step.get("look"):
            if step["look"] not in looks:
                looks.append(step["look"])
            step["look"] = f"look{looks.index(step['look'])}"
        plain.append(step)
    kinds, things = dict(kinds), {}
    for step in plain:
        if code := (step.get("options") or {}).get("thing"):
            if code not in things:
                some, more = dress.told_apart(begun.thing_parts(code), len(kinds))
                for part in some:
                    part.name = f"_thing{len(things)}"
                kinds |= more
                things[code] = some, more
            step["options"] = {**step["options"], "thing": things[code][0][0].name}
            if step.get("look"):
                step["keep"] = dress.main_of(things[code][1], None, paintbox.stuff(looks[int(step["look"][4:])].partition(" with ")[0]).kind)[1]
    start = [*(start or ()), *(part for some, _ in things.values() for part in some)] or None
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
        found = re.fullmatch(r"(~)?(?:look(\d+))?@?(own\d+)?(?:\.\d+)?", part.material.name)
        part.look = looks[int(found[2])] if found and found[2] else None
        part.base = kinds[found[3]] if found and found[3] and found[3] in kinds else None  # what the game made it of
        part.kept = bool(found and found[1])  # it keeps its own material, beside something new
        if part.base and part.look is None:
            part.material = part.base.source
    return parts, json.loads(note.read_text("utf-8"))


def start_key(parts):
    return hashlib.sha256(repr([(p.name, p.material.name, len(p.faces), [tuple(round(v, 3) for v in s) for s in p.spots[:200]]) for p in parts]).encode()).hexdigest()


# ---- paint ------------------------------------------------------------------------------------------------------------------------------
def look_of(text, unit=0.25):
    """What a piece is made of, from words: "black iron with studs, frame" """
    main, _, marks = text.partition(" with ")
    stuff = dress.natural(main)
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


def redressed(part, known):
    """The picture of the original with the new material on it, or None if a surface of its own is better: courses of bricks and boards have to lie level"""
    look, base = look_of(part.look), part.base
    if (two := re.search(r"(.+) with ([a-z]+) stripes$", part.look)) and not part.kept and paintbox.only_color(two[2]):  # "red and white tent": the original's own cloth, dyed in turns
        if (key := (part.look, id(base.source), base.region)) not in known:
            known[key] = material = base.source.like(dress.striped(base, look.stuff, dress.natural(re.sub(r"^[a-z]+ ", f"{two[2]} ", two[1]))).convert("RGBA"))
            material.name = f"{base.source.name} {len(known)}"
        return known[key]
    if not part.kept and (look.patterns or look.stuff.glows or base.stuff != look.stuff.kind and (look.stuff.busy or look.stuff.grain) or look.stuff.name.startswith("brick") or "brick" in look.stuff.name):
        return None
    key = part.kept, part.look, id(base.source), base.region
    if key not in known:
        picture = dress.beside(base, look.stuff) if part.kept else dress.dressed(base, look.stuff)
        known[key] = material = base.source.like(picture.convert("RGBA"))
        material.name = f"{base.source.name} {len(known)}"
    return known[key]


def painted(parts, code):
    """The parts with their materials painted, all in one picture with the shadows of their corners. What brought its own pictures keeps them"""
    builder, out, known = shapebox.Builder(None, None), [], {}
    for part in parts:
        faces, look, base = part.faces, part.look, getattr(part, "base", None)
        onto = redressed(part, known) if base and look else None
        if look is None and part.material.picture is not None or onto:
            own = [f for f in faces if abs((part.laid[f[1]][0] - part.laid[f[0]][0]) * (part.laid[f[2]][1] - part.laid[f[0]][1])
                                           - (part.laid[f[2]][0] - part.laid[f[0]][0]) * (part.laid[f[1]][1] - part.laid[f[0]][1])) > 1e-9]
            if own:
                out.append(part.like(part.spots, part.normals, part.laid, own, material=onto))
            faces = [f for f in faces if f not in {*own}]
            if not faces:
                continue
        if base and (look is None or part.kept):  # where it was cut one sees more of the same, and not all that lies on its picture
            here = known.setdefault(base.code, shapebox.Look(paintbox.Stuff(base.kind, base.cut(), max(0.1, base.meters[0] * (base.region[2] - base.region[0])), base.stuff if base.stuff in paintbox.KINDS else "stone")))
        elif look is None and part.material.picture is not None:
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
        self.start, self.kinds = beginning(draft["begin"]) if draft.get("begin") else None, {}
        if getattr(self.start, "named", False):
            self.start, self.kinds = dress.told_apart(self.start)
            self.solid = bool(re.search(dress.SOLID, f"{self.title} {draft['begin']}".lower()))
        self.names = [*dict.fromkeys(p.name for p in self.start or ())]
        self.todo, self.unused, self.told, self.missing = [], [], [], []
        self.parts, self.found = None, {"pieces": [], "loose": []}
        self.own = {furniture.one_of(w) for w in re.findall(r"[a-z]+", f"{self.title} {draft.get('begin') or ''}".lower())}  # "twist the pillar", and it is a pillar

    def read(self, lines):
        """Understands the steps, one after the other -> (how many were understood, why the next was not)"""
        for n, line in enumerate(lines):
            try:
                if step := self.part_painted(line):
                    self.todo.append(step)
                    continue
                line, gone = begun.without(self.about_all(line), self.names)
                step, unused = words.understood(line, self.names)
                if gone:
                    self.missing.append(gone)
                if step["do"] == "add" and self.names and not (step.get("rel") or step.get("at") or step.get("many")) and step["shape"] in ("lattice", "grid", "bars"):  # it lies on something, and nobody said on what
                    step, unused = words.understood(f"{line} on top of {'the lid' if 'lid' in self.names else 'everything'}", self.names)
                if step["do"] == "undo":
                    raise ValueError("undo stands alone, as the first step")
                if step["do"] in ("add", "paint"):
                    self.dressed(step)
                    if step["do"] == "paint" and (stripes := re.search(r"\bwith ([a-z]+) stripes\b", line.lower())) and paintbox.only_color(stripes[1]):
                        step["look"] = f"{step['look'].partition(' with ')[0]} with {stripes[1]} stripes"
                if step["do"] in ("fittings", "plated", "bands"):
                    step["look"] = step["look"] or ("brass" if step["do"] == "fittings" else "iron")
                if step["do"] == "bare":
                    step["only"] = [code for code, one in self.kinds.items() if one.stuff == "metal"]
                if step["do"] == "crack":  # as dark as the inside of a thing is
                    step["look"] = DARK
                if step["do"] == "paint" and self.kinds and not re.search(r"\b(?:completely|entirely|all of it|(?:and|with) (?:the |its |all )?(?:bands|lock|fittings))\b", line.lower()):
                    self.keeps(step)
                self.names = words.named_after(step, self.names)
            except ValueError as err:
                return n, str(err)
            self.todo.append(step)
            if unused := [w for w in unused if furniture.one_of(w) not in self.own]:
                self.unused.append((n, unused))
        return len(lines), ""

    def about_all(self, line):
        """"twist the pillar", and the pillar has pieces of its own: then all of it is meant. So is "the tip of the Black Iron Lamp Post", also of one that has only a body"""
        head = modelbook.head_of(self.title).split()
        nouns = [noun for many in range(len(head), 0, -1) if (noun := " ".join(head[-many:]))]
        several = lambda noun: sum(bool(re.fullmatch(rf"{re.escape(noun)}\d*", name)) for name in self.names) > 1  # the lantern of a lamp post is called post, too, and nobody means that
        nouns = [noun for noun in (*nouns, "body") if noun != "body" and several(noun) or not any(noun in (name, f"{name}s") for name in self.names)] if self.names else []
        return re.sub(rf"(?i)\b(?:the|its|my|this) (?:whole )?(?:{'|'.join(map(re.escape, nouns))})\b(?! ?\d)", "everything", line) if nouns else line

    def keeps(self, step):
        """A new material is meant for what the thing is mostly made of: a chest of black iron still has its bands and its lock"""
        within, piece = {}, step["piece"]
        for part in self.start:
            if piece in ("all", part.name) and part.material.name in self.kinds:
                within[part.material.name] = within.get(part.material.name, 0.0) + dress.measured([(part, face) for face in part.faces])[0]
        wanted = paintbox.stuff(step["look"].partition(" with ")[0]).kind if within else ""
        _, others = dress.main_of(self.kinds, within, wanted)
        if piece == "all" and re.search(rf"{begun.STATUE}|\b(?:brazier|candelabra|chandelier)s?\b", self.title.lower()):  # what is cast or carved is so from head to foot
            others = [code for code, one in self.kinds.items() if one.kind in dress.NEVER - {"creature"}]
        step["keep"] = [code for code in others if code in within and not (self.solid and self.kinds[code].kind == "dark")]

    def part_painted(self, line):
        """"paint the bands brass": what the original is made of has names, too"""
        if self.kinds and re.match(r"(?i)paint the (?:fittings|trim) [a-z ]+$", line) and not any(one.kind in dress.NAMES["fittings"] for one in self.kinds.values()):
            return words.understood(re.sub(r"(?i)^paint the (?:fittings|trim) ", "add fittings in the corners of everything, ", line), self.names)[0]
        line = re.sub(r"(?i)^(?:add|give it|with) (.{3,30}?) (trim|bands|straps|fittings|lock)\b.*", r"paint the \2 \1", line) if self.kinds else line  # "add gold trim": it has some
        found = re.match(rf"(?i)(?:paint|colou?r|make) (?:all )?(?:the |its )?({'|'.join(dress.NAMES)})\b (.+)", line) if self.kinds else None
        if not found or found[1].lower() in self.names or not (said := words.look_in(words.Text(found[2], []))):
            return None
        only = [code for code, one in self.kinds.items() if one.kind in dress.NAMES[found[1].lower()]]
        if not only:
            raise ValueError(f"it has no {found[1]}. It is made of: {dress.told(self.kinds)}")
        return {"do": "paint", "piece": "all", "look": said, "only": only}

    def dressed(self, step):
        """A piece of which nobody says what it is made of is of the same as what it is put to"""
        look = {s["name"]: s["look"] for s in self.todo if s["do"] == "add"} | {s["piece"]: s["look"] for s in self.todo if s["do"] == "paint"}
        near = look.get(step.get("piece") or step.get("to")) or look.get("all") or next(reversed(look.values()), "") or ("stone" if self.start is None or re.search(begun.OF_STONE, f"{self.title}".lower()) else "oak")
        if over := step.pop("over", ""):
            if not step["look"] and near not in look.values():
                self.told.append(f"What lies under it became {near}: name another material with it if that is wrong.")
            step["look"] = f"{over} {step['look'] or near}"
        elif not step["look"] and step.get("shape") == "thing":  # it looks as it does in the game
            pass
        elif not step["look"] and step.get("shape") in OF_ITSELF:
            step["look"] = OF_ITSELF[step["shape"]]
        elif step["do"] == "add" and step.get("shape") in OF_ITSELF and paintbox.only_color(step["look"]) and not paintbox.materials_in(step["look"]):  # a red cushion is of red cloth, and a blue flame gives blue light
            step["look"] = f"{step['look']} {OF_ITSELF[step['shape']].split()[-1]}" if step["shape"] != "flame" else f"glowing {paintbox.only_color(step['look'])} light"
        elif not step["look"]:
            step["look"] = near
            self.told.append(f"{step['name']} is of {near}, for no material was named.")
        elif step["do"] == "paint" and step["piece"] == "all" and self.kinds and not paintbox.materials_in(step["look"]) and paintbox.only_color(step["look"]):  # a dark green banner is of cloth
            main = [self.kinds[code] for code in dress.main_of(self.kinds)[0]]
            stuff = main[0].stuff if main else "other"
            step["look"] += f" {stuff}" if stuff in ("cloth", "wood", "stone", "metal", "leather") else f" {maker.plain_kind(near.partition(' with ')[0])}"
        elif step.get("shape") == "thing" and "_btl" in step["options"]["thing"] and not paintbox.materials_in(step["look"].replace("glowing", "")):
            step["look"] += " glass"
        elif not paintbox.materials_in(step["look"]) and paintbox.only_color(step["look"]):
            step["look"] += " light" if re.search(r"\b(?:glow|shin|bright)", step["look"]) else f" {maker.plain_kind(near.partition(' with ')[0])}"

    def carve(self):
        self.parts, self.found = carved([s for s in self.todo if s["do"] not in ("hinge", "spin")], self.start, self.kinds)
        return self

    def paint(self, code="sculpture"):
        return painted(self.parts, code)

    def moves(self):
        return movements(self.todo, self.found["pieces"])

    def mends(self, lines):
        """What the library puts right by itself before anybody sees it -> (the new steps anew, [what was wrong]). Only what no step asked for"""
        out, said, boxes = [*lines], [], {p["name"]: (p["low"], p["high"]) for p in self.found["pieces"]}
        first = len(self.todo) - len(lines)
        for n, step in enumerate(self.todo[first:]):
            lost = step["do"] == "add" and (n or first or self.start) and not (step.get("rel") or step.get("at") or step.get("moved")) and boxes.get(step["name"])
            if lost and any(name != step["name"] and (inside(lost, other) or furniture.one_of(step["name"].split()[-1]) not in begun.FRAME and shared(lost, other) > 0.02) for name, other in boxes.items()):
                out[n] = f"{lines[n]} on top of {'the lid' if 'lid' in boxes else 'everything'}"
                said.append(f"No place was named for the {step['name']}, and it would stand inside of the rest: it is on top now.")
        low, stood = min(a[2] for a, _ in boxes.values()), not self.start or min(p[2] for part in self.start for p in part.spots) < 0.02
        lost = any(s["do"] == "remove" or s["do"] == "trim" and s.get("side") == "under" for s in self.todo)
        moved = lambda some: any(s["do"] == "move" and s.get("piece") == "all" for s in some)
        under = next((n for n in reversed(range(len(self.todo))) if self.todo[n]["do"] == "add" and self.todo[n].get("rel") == "under" and self.todo[n].get("to") == "all"), None)
        if low > 0.02 and stood and lost and not self.found["loose"] and not moved(self.todo):
            out.append(f"move everything {low:.3f} m down")
            said.append(f"What it stood on is gone, so it was set down by {low:.2f} m.")
        elif low > 0.02 and not self.found["loose"] and (under is not None and not moved(self.todo[under:]) or re.search(begun.STATUE, self.title, re.I) and not re.search(IN_THE_AIR, self.title) and not moved(self.todo)):
            out.append(f"move everything {low:.3f} m down")  # a raven flies in the game's own files, and a statue of it stands
            said.append(f"{f'The {self.todo[under]["name"]}' if under is not None else 'It'} stands on the ground now. Before it was {low:.2f} m too high.")
        elif low < -0.02 and not self.start and any(s["do"] == "turn" and s.get("piece") == "all" for s in self.todo) and not any(s["do"] == "move" and s.get("piece") == "all" for s in self.todo):
            out.append(f"move everything {-low:.3f} m up")
        return out, said

    def unheld(self):
        """New pieces that touch nothing, or that nobody sees inside of the rest"""
        return {*self.found["loose"]} | {name for name, share in self.found.get("stuck", {}).items() if share > 0.6}

    def faults(self):
        """What is wrong with it, each with what to do"""
        out, pieces = [], self.found["pieces"]
        new = {s["name"] for s in self.todo if s["do"] in ("add", "split", "fittings", "plated", "bands")}
        stood = min((p[2] for part in self.start or () for p in part.spots), default=0.0)  # a chandelier hangs in the game's own files, and the pegs of a tent are in the ground
        around = {s["name"] for s in self.todo if s["do"] in ("fittings", "plated", "bands")}  # what sits on all corners is as large as what it sits on
        for n, one in enumerate(pieces):
            rest = [p for p in pieces if p is not one]
            if one["name"] not in new or not rest:
                continue
            if one["name"] not in around and (twin := next((p for p in rest if p["name"] not in around and shared((one["low"], one["high"]), (p["low"], p["high"])) > 0.6), None)):
                out.append(f"{one['name']} and {twin['name']} stand in one another, as two bodies in the same place. \"remove the {one['name']}\" leaves one.")
            size = [b - a for a, b in zip(one["low"], one["high"])]
            others = [max(p["high"][i] for p in rest) - min(p["low"][i] for p in rest) for i in range(3)]
            i = max(range(2), key=lambda i: size[i])
            if size[i] > 1.6 * max(others) and (self.start or one["name"] != self.todo[0].get("name")):  # the first is what the others are put on
                out.append(f"The {one['name']} is {size[i]:.2f} m {'wide' if not i else 'deep'}, and all the rest only {max(others):.2f} m large. If that isn't meant: \"make the {one['name']} {others[i]:.2f} m {'wide' if not i else 'deep'}\".")
        for name, share in self.found.get("stuck", {}).items():
            if share > 0.6 and not any(s["do"] == "cut" and s.get("with") == name for s in self.todo):
                out.append(f"The {name} is mostly inside of the rest, where nobody sees it. \"move the {name} 0.2 m up\", or to the front, brings it out.")
        for do, much in self.found.get("did", ()):
            if much < 0.004 and do != "circle":  # that one says so itself
                out.append(f"\"{do}\" changed nothing that one sees. Say it stronger, or for a larger piece.")
        low, high = [min(p["low"][i] for p in pieces) for i in range(3)], [max(p["high"][i] for p in pieces) for i in range(3)]
        touched = {s.get(key) for s in self.todo for key in ("piece", "name", "to") if s["do"] not in ("paint", "add", "hinge", "spin")} | new  # what hangs in the original hangs there as its makers wanted it
        for name in [name for name in self.found["loose"] if not self.start or name in touched]:
            out.append(f"{name} floats: a part of it touches nothing. Move it to what holds it: \"move the {name} on top of the {max((p for p in pieces if p['name'] not in self.found['loose']), key=lambda p: math.prod(b - a + 0.01 for a, b in zip(p['low'], p['high'])), default={'name': 'body'})['name']}\".")
        if low[2] > max(0.02, stood + 0.02) and not self.found["loose"]:
            out.append(f"It hangs {low[2]:.2f} m above the ground: \"move everything {low[2]:.2f} m down\".")
        if low[2] < min(-0.02, stood - 0.02):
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
            if p["open"] and p["faces"] > 1 and not self.start and p["name"] not in {s["name"] for s in self.todo if s.get("shape") == "thing"}:
                out.append(f"{p['name']} has open edges: somebody sees through it from behind.")
        return out

    def said(self):
        """The pieces with their sizes and places"""
        pieces, looks = self.found["pieces"], {}
        for part in self.parts:
            looks.setdefault(part.name, []).append(f"its {dress.CALLED.get(part.base.kind, part.base.kind)}".replace("its other", "its own picture") if part.base and (part.kept or not part.look) else "dark cracks" if part.look == DARK else part.look or "its own picture")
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


def inside(one, other):
    return all(c - 0.005 <= a and b <= d + 0.005 for a, b, c, d in zip(*one, *other))


def shared(one, other):
    """How much of the room of both boxes both have, 0 to 1"""
    both = math.prod(max(0.0, min(b, d) - max(a, c)) for a, b, c, d in zip(*one, *other))
    return both / max(1e-9, sum(math.prod(b - a for a, b in zip(*box)) for box in (one, other)) - both)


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
    if not (likes := begun.nearest(title)[:3]):
        raise ValueError(f"The game has nothing that is called like {modelbook.head_of(title)!r}. Say another word for it, or build it: steps=[\"add a box called body, 1 x 0.6 x 0.5 m, oak\"]")
    return "\n".join([*(f"- {modelbook.told(like, haks)}" for like in likes), f"Begin with one: sculpt({title!r}, begin=\"{likes[0].code}\", steps=[what shall be different])."]), modelbook.page(likes, haks)


def again(lines, draft):
    """Whether steps build the body that is there already. Somebody has the same wish on another day, and two bodies in one another are wanted by nobody"""
    before = draft["steps"]
    body = r"^add .*\b(?:called|named) (?:the )?body\b"
    return bool(lines and re.search(body, lines[0], re.I)) and (bool(draft.get("itself")) or any(re.search(body, line, re.I) for line in before) and lines[0] != before[-1])


def onward(title):
    """The very next calls. A small model said "looks good" here and asked the user for the name of the module, and nothing stood anywhere"""
    first = "" if bench.open_now() else "No module is open: if the user named none, open_module(\"my_module\", create=true) makes one. "
    return (f"Right? Then go on now, without a question to the user. {first}The place that the wish names is an area: new_area, unless it is there. "
            f"Bring it there, and only so: make_thing(\"sculpted {title}\", area=\"NAME OF THE AREA\").")


def brought(title, area, bring):
    """Brings a finished one into the area that the wish names -> (what to say, why it could not be done)"""
    if not (area and bring):
        return "", ""
    try:
        came = bring(f"sculpted {title}", area)
    except (ValueError, RuntimeError) as err:
        return "", f"It could not be brought into {area}: {str(err).rstrip('. ')}."
    if why := re.search(r"^Not placed: (.+)", came, re.M):  # such as a hall that has no floor yet
        return "", f"It is in the module, but IT STANDS NOWHERE YET: {why[1]}"
    return f"IT IS BROUGHT INTO {area}, nothing more to do for it: {came}", ""


FAILED = {}  # the last call that could not be done, and why


def sculpted(name, lines, begin="", look_at="", bring=None):
    """What the tool sculpt does -> (what to say, a picture or None). bring(a sentence for make_thing, area) brings a whole wish into its area at once. A small model gave the same step thirteen times"""
    call = str(name), tuple(words.lines_of(lines)), str(begin), str(look_at)
    if call in FAILED:
        raise ValueError(f"That is word for word the call that failed just now, and it fails again: {FAILED[call]} Nothing was changed. Say it another way, or leave it out and tell the user so: what is there can go into the module as it is.")
    FAILED.clear()
    try:
        return done(name, lines, begin, look_at, bring)
    except ValueError as err:
        FAILED[call] = f"{err}".rstrip(". ") + "."
        raise


def done(name, lines, begin="", look_at="", bring=None):
    title, lines, said, plan = " ".join(str(name or begin).split()), words.lines_of(lines), [], None
    area = ""
    if name and (thing := wish.thing_of(name)) != name:
        area = wish.place_of(name)
        name, title = thing, thing
        said.append(f"{area or 'The place'} is an area and no thing: this is only the {wish.title_of(thing)}.")
    if name and (area or wish.is_wish(name) or not (lines or begin or look_at or kept(title)) and begun.made_new(wish.title_of(name))[0]):  # the user's own words: the steps are made of them
        asked, title = title, wish.title_of(name)
        there, likes = kept(title), begun.nearest(title)
        new = bool(begun.made_new(title, asked)[0])
        if there and there.get("asked") == wish.plain(asked) and not begin and not look_at and (not lines or lines == there.get("given")):
            came, trouble = brought(title, area, bring)
            return f"The {title} is there already, just as these words say. Nothing was changed. {trouble + ' ' if trouble else ''}{came or onward(title)}", None
        if there and there.get("asked", wish.plain(asked)) != wish.plain(asked):  # another wish for a thing that is called the same
            said.append(f"The {title} of before was another one ({there['asked']}): this one takes its place.")
            there = None
        if not there and (likes or new) and (str(begin).lower().strip() in (*begun.NOTHING, *begun.ANEW) and begin or re.search(begun.SCRATCH, " ".join([str(begin), *lines]), re.I)) and not re.search(begun.SCRATCH, asked, re.I):
            begin, lines = "", []  # a small model says it by itself, and builds a throne that is a block
            said.append("It was begun with the game's own thing all the same, for that looks far better. Only if the user wants none of it: the same call once more.")
        if not there and str(begin).lower().strip() not in begun.NOTHING and str(begin).strip() != "?" and not re.search(begun.SCRATCH, " ".join([asked, *lines]), re.I):
            if not (likes or new) and not lines:
                raise ValueError(f"The game has nothing that is called like {modelbook.head_of(title)!r}, so there is nothing to begin with. Say another word for it, or give steps that build it from the largest piece on, or tell the user that it can't be made well")
            chosen = next((like for like in likes if like.code == str(begin).strip()), None)
            plan = wish.read(asked, chosen) if likes or new else None
        if plan:
            begin, given = chosen.code if chosen else "", lines
            if lines:
                said.append("Your steps were not needed: they are made of the words of the wish. What the picture still lacks is a new call with that step alone.")
            lines = plan.steps
            if plan.fresh:  # the game has nothing like it
                begin, (lines, formed) = "from scratch", begun.shaped(title, lines)
                said += [f"The game has nothing that is a {modelbook.head_of(title)}, so it was built from {'the things that lie in it' if re.match(begun.HEAP, title.lower()) else 'plain shapes'}.", *formed]
    if not title:
        raise ValueError('name: how the thing is called, such as "Iron Chest". Give it with each call')
    if (free := re.sub(begun.SCRATCH, "", title, flags=re.I).strip()) and free != title or any(re.search(begun.SCRATCH, line, re.I) for line in lines):  # "Black Chest from scratch"
        lines = [left for line in lines if (left := re.sub(begun.SCRATCH, "", line, flags=re.I).strip(" .,;:")) and not re.fullmatch(r"(?i)(?:begin|start|build|make|sculpt)(?: (?:it|this|anew|everything))?", left)]
        title, begin = free or title, "" if (old := kept(free or title)) and not old["begin"] and old["steps"] and not begun.builds(lines) else "from scratch"  # said again with each call it doesn't begin again
    nothing, itself, anew = str(begin).lower().strip() in begun.NOTHING, False, str(begin).lower().strip() in begun.ANEW
    begin = "" if anew else begin
    if begin and title.lower() == " ".join(str(begin).split()).lower() and begun.builds(lines):  # begin only says its name once more
        begin = ""
    if not name and re.fullmatch(r"[A-Za-z' -]+", str(begin)) and not nothing and (begun.builds(lines) or begun.nearest(title, lines)):  # a small model says only once how it is called, and says it here
        begin = ""
    draft = None if anew or plan else kept(title)
    if str(begin).strip() == "?":
        return looked_up(title)
    if draft and not begin and draft["steps"] and again(lines, draft):
        said.append(f"Begun anew: a {title} of before had a body, too, and these steps build one. To go on with a sculpture give only the new steps.")
        begin, draft = ("", None) if draft.get("itself") else ("from scratch", draft)
    if not begin and not draft:
        begin, lines, more = begun.begun_with(title, lines)
        itself = bool(begin)
        said += more
    elif begin and not nothing and (like := begun.like_of(begin)):  # also what somebody chose gets the material of its name, and a body in the steps is that one
        begin, lines, more = begun.begun_with(title, lines, like)
        said += more
    elif draft and draft["steps"] and not begin:
        said.append(f"This goes on with the {draft['title']} of before ({len(draft['steps'])} steps). begin=\"from scratch\" or another name starts anew.")
    has = [line for line in said if line.startswith("Left out")]  # what the original has already belongs to it as much as a step
    if begin:
        draft = {"title": title, "begin": "" if nothing or begin == "from scratch" else str(begin), "steps": [], **({"itself": True} if itself else {}), **({"has": has} if has else {})}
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
    if not plan and lines and not (draft["begin"] or draft["steps"]) and (figure := re.search(FIGURES, f"{title} {' '.join(lines)}".lower())):
        kind = figure[1] if figure[1] not in ("head", "torso") else "statue"
        said.append(f'A figure can\'t be built of such steps. If the wish is a {kind} of the game that is changed, begin with it: sculpt("{title}", begin="{kind.capitalize()}", steps=["cut off the top 0.4 m of everything"]).')
    elif not plan and lines and not (draft["begin"] or draft["steps"]) and (likes := begun.nearest(title, lines)):
        said.append(f"For its proportions, of the game: {modelbook.told(likes[0], tuple(bench.module_haks()))}. begin=\"{likes[0].code}\" goes on from that one instead.")
    if not (lines or draft["steps"] or draft["begin"]):
        raise ValueError('steps: say what to do, one sentence for each, such as ["add a box called body, 1 x 0.6 x 0.5 m, black iron", "add a lattice on top of the body, rusty iron"]')
    before, work, wrong, unread = draft["steps"], Work(draft), "", []
    work.read(before)
    first, work.unused, work.told, work.missing = len(work.todo), [], [], []
    good, why = work.read(lines)
    while good < len(lines) and (plan or len(lines) > 1):  # one that nobody understands is left out and named, and the others are done
        unread.append(f"NOT DONE: {lines[good]!r}: {why}. Say it another way.")
        if plan:
            unread[-1] = f"LEFT OUT: {lines[good]!r}: {why}."
        lines = [*lines[:good], *lines[good + 1:]]
        work = Work(draft)
        work.read(before)
        work.unused, work.told, work.missing = [], [], []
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
        if plan:  # what has no place on the original is left out and named, and the rest of the wish is done
            unread.append(f"LEFT OUT: {lines[good]!r}: {why}.")
            gone = re.search(r" called ([a-z ]+)$", lines[good])  # and what would be done to it
            lines = [*lines[:good], *(line for line in lines[good + 1:] if not (gone and re.search(rf"\bthe {gone[1]}\b", line)))]
            work = Work(draft)
            work.read(before)
            work.unused, work.told, work.missing = [], [], []
            good, why = work.read(lines)
            continue
        work = Work(draft)
        work.read(before)
        work.unused, work.told, work.missing = [], [], []
        work.read(lines[:good])
        if not (work.todo or work.start):
            raise ValueError("\n".join([*unread, f"Not done: {lines[good]!r}: {why}. Nothing was made"]))
    while plan and (bad := next((n for n, s in enumerate(work.todo[first:]) if s["do"] in ("add", "fittings", "plated", "bands") and s["name"] in work.unheld()), None)) is not None:
        unread.append(f"LEFT OUT: {lines[bad]!r}: it would not touch what it belongs to, or lie hidden inside of it.")
        lines = [*lines[:bad], *lines[bad + 1:]]
        work = Work(draft)
        work.read(before)
        work.unused, work.told, work.missing = [], [], []
        good, why = work.read(lines)
        work.carve()
    if plan:
        unread += [f"LEFT OUT: {what!r}: {why_}." for what, why_ in plan.left]
        if odd := wish.strange(plan.asked, work.todo[first:]):
            raise ValueError(f"Nothing was made: {', '.join(odd)} has no word in the wish. Please report this")
        unread += [f"LEFT OUT: {what!r}: no step was made of it. Give it as a step of its own." for what in wish.missing(plan.asked, work.todo, [*work.names, *begun.HAS.get(draft["begin"], ())], [what for what, _ in plan.left]) if not any(what.split()[-1] in line or what.split()[-1].rstrip("s") in wish.CLOTH and "the cloth" in line for line in unread)]
        if own := [what for what, why_ in plan.left if why_.startswith("the original has its own")]:
            draft["has"] = [*draft.get("has", ()), f"The original has its own: {', '.join(own)}."]
        draft |= {"asked": plan.asked, "given": given, "left": [what for what, _ in plan.left]}
    anew, mended = work.mends(lines[:good])
    if anew != lines[:good]:
        try:
            other = Work(draft)
            other.read(before)
            other.missing = []
            if other.read(anew)[0] == len(anew):
                other.carve().moves()
                other.unused, other.told = work.unused, work.told
                work, lines, good = other, [*anew, *lines[good:]], len(anew)
                said += mended
        except ValueError:  # then it is shown as it was, with its faults
            pass
    if good < len(lines):
        rest = lines[good + 1:]
        wrong = f"NOT DONE: {lines[good]!r}: {why}." + (f" The {len(rest)} after it weren't tried: say it another way, and give them again behind it." if rest else " Say it another way.")
    draft["steps"] = [*before, *lines[:good]]
    keep(draft)
    named = next((word for word in ("bands", "lock", "brass", "wood", "stone") for one in work.kinds.values() if one.kind in dress.NAMES[word]), "")
    if named and len({one.kind for one in work.kinds.values()} - {"dark"}) > 1 and not before:
        said.append(f"It is made of {dress.told(work.kinds)}. A material for all of it goes to the most of it, and the rest stays as it is beside that; \"paint the {named} ...\" changes only that.")
    said += unread + [wrong] * bool(wrong) + work.said() + work.told + work.found.get("told", [])
    if lines and lines[:good] and len(before) >= good and before[-good:] == lines[:good]:
        said.append("That is the same step as before. If the picture is still not right, say it another way, or take it back with \"undo\".")
    said += [f"In {lines[n]!r} I did not use: {', '.join(unused)}." for n, unused in work.unused]
    if missing := list(dict.fromkeys([*work.missing, *(word for _, unused in work.unused for word in unused if word in begun.PIECES and word not in {p["name"] for p in work.found["pieces"]})])):  # "on top of the lid" of a box without one
        said.append(f"LOOK: It has no {' and no '.join(missing)}{', so what belongs there is put to all of it' if work.missing else ''}. \"add a {missing[0]} on top of the body\" gives it one, and begin=\"?\" shows what the game has with one.")
    faults = work.faults()
    said += [f"LOOK: {line}" for line in faults]
    if not plan and draft.get("asked") and (odd := wish.strange(draft["asked"], work.todo[first:])):
        said.append(f"LOOK: the wish has no word for the {' and the '.join(odd)}. If the user didn't ask for it since: \"undo\".")
    if itself and not plan and (sentence := begun.ready(title, work.todo)):
        said.append(f"make_thing knows such a one, too, without Blender and in one call: make_thing(\"{sentence}\"). Sculpt it where the wish asks for that, or for more.")
    sized = itself and any(s["do"] == "size" and s["piece"] == "all" for s in work.todo)  # a size that the steps named was said above already
    as_there = draft.get("begin") and not any(s["do"] in ("size", "add") for s in work.todo)  # nobody changed the size that the game gave it
    if not sized and not as_there and (odd := begun.compared(title, work.found["pieces"])):
        said.append(f"LOOK: {odd}")
    if moves := work.moves():
        said.append("It moves: " + "; ".join(f"{', '.join(spec['parts'])} ({word})" for word, spec in moves.items() if word != "hinges") + ".")
    parts = work.paint()
    draft["boxes"] = {p["name"]: (p["low"], p["high"]) for p in work.found["pieces"]}
    draft["seen"] = {"faults": len(faults), "materials": len({part.look or part.base and part.base.kind for part in work.parts}), "changed": dict(work.found.get("did", ()))}
    keep(draft)
    if plan and plan.fresh:
        draft["fresh"] = True
        keep(draft)
    elif near := begun.alike(title, work.parts, draft["begin"]):
        keep(draft | {"near": near[1:]})
        if near[1] < begun.LEAST:
            said.append(f"LOOK: Its outline has only {near[1]:.0%} of that of {near[0].name} in the game, so hardly anybody will take it for one. If the wish wants it so, fine. If not: begin=\"{near[0].code}\" goes on from that one.")
    came, trouble = brought(title, area if plan else "", bring)
    said += [trouble] * bool(trouble)
    if came:
        said.append(f"{came}\nTell the user in one or two sentences what it is{' and what was LEFT OUT' if any(line.startswith('LEFT OUT') for line in unread) else ''}. A change that the user asks for: name={title!r} and only the new steps.")
    elif plan:
        said.append(f"All of the wish that could be made is made{'; tell the user what was left out' if any(line.startswith('LEFT OUT') for line in unread) else ''}. Add nothing that the user didn't name. A change that the user asks for: name={title!r} and only the new steps. IT IS NOT IN THE MODULE YET. {onward(title)}")
    else:
        said.append(f"Look at the picture: is it what was wanted? If not, sculpt again with name={title!r} and only the new steps (\"undo\" takes the last one back). "
                f"{onward(title)}")
    return "\n".join(said), picture_of(parts, title, look_at, work.found["pieces"])


# ---- what a trial looks at ----------------------------------------------------------------------------------------------------------------
def read_again(draft):
    """The steps of a sculpture as chisel.py got them, and {piece: (its size box)} is in draft["boxes"]"""
    work = Work(draft)
    work.read(draft["steps"])
    return work


def looks_of(draft):
    """What the largest piece is made of: a "black iron chest" that is brown was painted by nobody"""
    boxes = draft.get("boxes") or {}
    largest = max(boxes, key=lambda name: math.prod(b - a + 0.01 for a, b in zip(*boxes[name])), default="")
    return next((s["look"] for s in reversed(read_again(draft).todo) if s["do"] in ("add", "paint") and (s.get("piece") or s["name"]) in (largest, "all")), "")


def is_of(words):
    """A check for a trial: of what the thing is"""
    return lambda old, new: any(re.search(words, looks_of(draft)) for draft in there(new))


def high_up(words):
    """... a piece called so is in its upper half, and not at its foot"""
    def check(old, new):
        for draft in there(new):
            boxes = draft.get("boxes") or {}
            top = max((high[2] for _, high in boxes.values()), default=0)
            if any(re.search(words, name) and low[2] > 0.4 * top for name, (low, _) in boxes.items()):
                return True
        return False
    return check


def opens_in_front(old, new):
    return any(s["do"] == "cut" and s.get("rel") == "front" for draft in there(new) for s in read_again(draft).todo)


def faultless(old, new):
    """Nothing floats, is stuck inside the rest or changed nothing: what the last picture was told to have"""
    return bool(there(new)) and all(draft.get("seen", {}).get("faults") == 0 for draft in there(new))


def of_several(least):
    """... it is made of several materials: a chest of black iron alone, without bands and lock, had all its points"""
    return lambda old, new: any(draft.get("seen", {}).get("materials", 0) >= least for draft in there(new))


def shaped_by(do, least=0.02):
    """... the mesh really has another shape by such a step, as a share of its size: the word "twist" alone twists nothing"""
    return lambda old, new: any(draft.get("seen", {}).get("changed", {}).get(do, 0) >= least for draft in there(new))


def as_wished(asked):
    """... no piece without a word of the wish, no word of it left without a piece or a line that names it. The first ten of a small model had 24 of 24 points and looked like nothing"""
    asked = asked.partition(". ")[0]

    def check(old, new):
        for draft in there(new):
            work = read_again(draft)
            own = [*dict.fromkeys(p.name for p in work.start or ()), *re.findall(r"[a-z]+", work.title.lower())]
            if wish.unfit(asked, work.todo, own, draft.get("left", ())) or not all(good for _, good in scored(draft, work)):
                return False
        return bool(there(new))
    return check


def such_a_thing(draft):
    """Whether it was begun with what the wish names, and not with something that only shares a word with it: a knight's tomb was begun with a death knight, and a pile of coins with sand"""
    if draft.get("fresh"):
        return True
    like = draft.get("begin") and begun.like_of(draft["begin"])
    return bool(like) and any(like.code == one.code for one in begun.nearest(draft["title"]))


def scored(draft, work=None):
    """[(a thing that the wish says, whether it is there)] of one sculpture"""
    if work is None:
        work = read_again(draft)
    own = [*dict.fromkeys(p.name for p in work.start or ()), *(one.kind for one in work.kinds.values()), *re.findall(r"[a-z]+", draft["title"].lower()), *begun.HAS.get(draft.get("begin"), ())]
    return wish.points(draft.get("asked") or draft["title"], work.todo, own, draft.get("left", ()), such_a_thing(draft))


def nothing_added(old, new):
    """A small model wished for cracks in a statue and got a block of stone on its feet"""
    return bool(there(new)) and not any(s["do"] == "add" for draft in there(new) for s in read_again(draft).todo)


def there(new):
    """The sculptures that stand in this module"""
    codes = {one["code"] for one in new.things if one["own"]}
    return [draft for draft in map(kept, all_kept()) if draft.get("code") in codes]


def ours(new):
    """What they were made of"""
    return [f"begun from {draft['begin'] or 'nothing'}: {'; '.join([*draft.get('has', ()), *draft['steps']])}".lower() for draft in there(new)]


def looks_like_one(old, new):
    """Not the words of the steps but the thing itself: its outline and size beside those of the game's own. A slab of 2 m with the word lattice in its steps is no chest"""
    near = [draft.get("near") or draft.get("fresh") and (1.0, 1.0) for draft in there(new) if such_a_thing(draft) or not draft.get("asked")]
    return len(near) == len(there(new)) > 0 and all(one and one[0] >= begun.LEAST and 0.4 <= one[1] <= 2.5 for one in near)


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


def behind(name, sentence):
    """shelf.Maker.behind: "sculpted Black Chest" stays the same words when its lid gets another shape"""
    draft = kept(title) if (title := meant(name, naming.how_many(sentence)[1])) else None
    return [draft["begin"], draft["steps"]] if draft else None


def all_made(rows, tools):
    """shelf.Maker.made"""
    files, prints, out, there = {}, {}, [], workshop.those_in(tools.hak, tools.own)
    names = modelbox.taken(tools.hak, tools.haks)
    place = bench.data / "for_blender" / "things"
    place.mkdir(parents=True, exist_ok=True)
    for n, (name, sentence) in enumerate(rows):
        many, one = naming.how_many(sentence)
        title = meant(name, one)
        work, comment = Work(kept(title)), f"sculpted {title}"
        work.read(work.draft["steps"])
        work.carve()
        same = next((code for code, (_, before) in there.items() if before.strip().lower() == comment.lower()), None)
        code, called = (same, name or there[same][0]) if same else naming.named(name or title, comment, True, there, names)
        known = code in there
        parts, moves = work.paint(code), work.moves()
        if work.draft.get("code") != code:
            keep(work.draft | {"code": code})
        path = place / f"{code}.glb"
        glb.write(path, parts)
        use = tools.look.get("use") or ("container" if moves and "open" in moves or re.search(r"\b(?:container|chest|crate|coffer|casket|trunk|loot)\b", f"{sentence} {title}".lower()) else "usable" if re.search(r"\busable\b", sentence) else "static")
        solid = tools.look.get("solid")
        cells = workshop.light_of(parts, tools.table("lightcolor"))
        more, said, seen, film = modelbox.placeable(code, called, path, None, True if solid is None else solid, use, tools.haks, tools.table("placeables"), cells, moves, None, tools.table, comment=comment,
                                                 was=modelbox.made_before(tools.hak, code, tools.own, "utp") if known else None)
        prints |= {file: more.pop(file) for file in [*more] if file.endswith(".utp")}  # they live in the module, where they can be opened and changed
        files |= more
        there[code] = called, comment
        low, high = glb.box(parts)
        size = [b - a for a, b in zip(low, high)]
        faults = [f"LOOK: {line}" for line in work.faults()]
        kinds = {"static": "scenery", "usable": "usable", "container": "a container"}[use]
        told = " ".join([f"{'Changed' if known else 'Made'} {called!r}, blueprint {code}, {kinds}, {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} m, sculpted in {len(work.draft['steps'])} steps.",
                         *([] if tools.trying else [s for s in said if not s.startswith("Repaired:")]), *faults])
        out.append(Thing(n, code, called, not known, told, workshop.picture_of([workshop.Made(code, called, comment, seen, size, use, [], [], None, path, True)]) if not n and tools.pictures else None,
                         many, "placeable", max(size[:2]) / 2 + 0.1, film, f"To change it: sculpt with name={title!r} and new steps, then make_thing(\"sculpted {title}\") again."))
    return files, prints, out


MAKER = Maker(claims, all_made, behind=behind)
