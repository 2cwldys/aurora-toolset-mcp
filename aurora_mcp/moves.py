"""The movements of a monster: those of its donor, changed bone by bone, or keyframed in Blender. As text of a model, and as pictures."""
import bisect
import functools
import math
import re
import struct

import glb
from modelbox import game
from gamemodels import rotated

# what people say -> the animations: of creatures with their own (c...), and of those that move like people, with each kind of weapon
ARMS = ("nw", "1h", "2h", "2w", "pl")
NAMES = {"idle": ("cpause1", "pause1"), "walk": ("cwalk", "walk"), "run": ("crun", "run"),
         "attack": ("ca1slashl", "ca1slashr", "ca1stab", *(f"{a}{kind}" for a in ARMS for kind in ("slashl", "slashr", "slasho", "stab"))),
         "bite": ("ccloseh", "cclosel"), "reach": ("creach", *(f"{a}reach" for a in ARMS)), "ready": ("creadyr", "creadyl", *(f"{a}ready{s}" for a in ARMS for s in "rl")),
         "hurt": ("cdamagel", "cdamager", "cdamages", "damagel", "damager", "damages"), "taunt": ("ctaunt", "taunt"), "dodge": ("cdodgelr", "cdodges", "dodgelr", "dodges"),
         "parry": ("cparryl", "cparryr", *(f"{a}parry{s}" for a in ARMS for s in "rl")), "knocked down": ("ckdbck", "kdbck"), "dying": ("ckdbckdie", "kdbckdie"),
         "dead": ("cdead", "deadbck"), "spasm": ("cspasm", "spasm"), "cast": ("ccastout", "castout"), "conjure": ("cconjure1", "conjure1"), "bow": ("bow",), "talk": ("tlknorm",)}
FREE = {"cpause1", "ctaunt", "cspasm", "pause1", "pause2", "taunt", "spasm"}  # may take as long as they like; the game times all others: steps, blows, falls
LOOPS = {"cpause1", "cwalk", "crun", "creadyr", "creadyl", "ccwalkf", "ccwalkb", "ccwalkl", "ccwalkr", "ccastoutlp", "cconjure1", "cgetmidlp", "cdisappearlp", "cspasm",
         "pause1", "pause2", "walk", "run", "cwalkf", "cwalkb", "cwalkl", "cwalkr", "conjure1", "tlknorm", "spasm", *(f"{a}ready{s}" for a in ARMS for s in "rl")}


OTHER = {100: "glow", 128: "fade", 88: "flames", 76: "light", 36: "size"}  # what a binary model calls them
IN_TEXT = {"selfillumcolorkey": "glow", "alphakey": "fade", "birthratekey": "flames", "colorkey": "light", "scalekey": "size"}


class Bone:
    """One node of a model. spots: its corners where they stand; weights: for each, {bone: how much it moves along}"""
    def __init__(self, name, above, here, turn):
        self.name, self.above, self.here, self.turn = name, above, here, turn  # turn: a quaternion (x, y, z, w)
        self.spots, self.laid, self.faces, self.weights, self.picture, self.number, self.links = [], [], [], [], "", 0, None

    def place(self, spot):
        spot = tuple(a + b for a, b in zip(rotated(spot, self.turn), self.here))
        return self.above.place(spot) if self.above else spot

    def inside(self, spot, size=1.0):
        """The other way: where it is for this bone, in a creature that is size times as large"""
        spot = self.above.inside(spot, size) if self.above else spot
        x, y, z, w = self.turn
        return rotated(tuple(a - b * size for a, b in zip(spot, self.here)), (-x, -y, -z, w))


class Move:
    """One animation. turns: {bone: [(time, quaternion)]}, places: {bone: [(time, spot)]}, both inside the bone above; events: [(time, name)]"""
    def __init__(self, name, long, blend=0.25, turns=None, places=None, events=None):
        self.name, self.long, self.blend, self.turns, self.places, self.events = name, long, blend, turns or {}, places or {}, events or []
        self.other = {}  # {bone: what else changes: glow, fade, flames}


def product(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def back(q):
    return -q[0], -q[1], -q[2], q[3]


def between(a, b, part):
    if sum(x * y for x, y in zip(a, b)) < 0:
        b = tuple(-v for v in b)
    mixed = tuple(x + (y - x) * part for x, y in zip(a, b))
    long = math.sqrt(sum(v * v for v in mixed)) or 1
    return tuple(v / long for v in mixed)


def at(keys, time, mix):
    """The value of [(time, value)] at a moment"""
    n = bisect.bisect_right([t for t, _ in keys], time)
    if n == 0 or n == len(keys):
        return keys[min(n, len(keys) - 1)][1]
    (t0, a), (t1, b) = keys[n - 1:n + 1]
    return mix(a, b, (time - t0) / (t1 - t0) if t1 > t0 else 0)


line = lambda a, b, part: tuple(x + (y - x) * part for x, y in zip(a, b))


def degrees(x, y, z):
    """Turned around the axes of the whole creature: x nods forward, y leans to its right, z turns to its left"""
    out = (0.0, 0.0, 0.0, 1.0)
    for axis, angle in enumerate((-x, y, z)):  # it looks to +y
        half = math.radians(angle) / 2
        out = product(tuple(math.sin(half) if n == axis else 0.0 for n in range(3)) + (math.cos(half),), out)
    return out


def dense(keys, seconds, even=False, most=30):
    """[(time, (x, y, z))] in degrees with so many steps that a full turn is one. even: at the same speed all the time, else each step starts and ends softly"""
    ease = lambda a, b, part: line(a, b, part if even else part * part * (3 - 2 * part))
    times = {0.0, *(t for t, _ in keys)}
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        steps = max(1 if even else 6 if a != b else 1, math.ceil(max(abs(x - y) for x, y in zip(a, b)) * (1 if even else 1.5) / most))
        times |= {t0 + (t1 - t0) * n / steps for n in range(steps)}
    return [(t, at(keys, t, ease)) for t in sorted(round(t, 4) for t in times) if t <= seconds + 0.001]


def of_donor(model, wanted=None):
    return dict(whole(model)) if wanted is None else {name: move for name, move in found_in(model, frozenset(wanted)).items()}


@functools.lru_cache(8)
def whole(model):
    return found_in(model, None)


def found_in(model, wanted, more=None):
    """{name: Move} of a model and of those it borrows from. more: files that go before the game's"""
    out, scale = {}, 1.0
    for _ in range(6):
        data = (more or {}).get(f"{model}.mdl") or game().get(f"{model}.mdl")
        if not data:
            break
        if data[:4] != b"\0\0\0\0":
            for name, body in re.findall(r"(?ims)^\s*newanim\s+(\S+)[^\n]*\n(.*?)^\s*doneanim", data.decode("latin1")):
                if name.lower() not in out and (wanted is None or name.lower() in wanted):
                    out[name.lower()] = from_text(name.lower(), body, scale)
            head = data.decode("latin1").split("beginmodelgeom")[0]
            find = lambda key, other: m[1] if (m := re.search(rf"(?mi)^\s*{key}\s+(\S[^\n]*?)\s*$", head)) else other
            model, scale = find("setsupermodel", "x null").split()[-1].lower(), scale * float(find("setanimationscale", "1"))
            continue
        get = lambda form, at_: struct.unpack_from("<" + form, data, 12 + at_)
        text = lambda at_, size: data[12 + at_:12 + at_ + size].split(b"\0")[0].decode("latin1").lower()
        first, many = get("2I", 120)
        for n in range(many):
            start, = get("I", first + 4 * n)
            name = text(start + 8, 64)
            if name in out or wanted is not None and name not in wanted:
                continue
            long, blend = get("2f", start + 112)
            events, count = get("2I", start + 184)
            move = out[name] = Move(name, long, blend, events=[(get("f", events + 36 * e)[0], text(events + 36 * e + 4, 32)) for e in range(count)])

            def walk(node):
                bone, keys, values = text(node + 32, 32), *(get("I", node + o)[0] for o in (84, 96))
                for k in range(get("I", node + 88)[0]):
                    kind, rows, times, where, _ = get("iHHHb", keys + 12 * k)
                    if kind in OTHER and rows > 1:
                        move.other.setdefault(bone, set()).add(OTHER[kind])
                    if kind in (8, 20):
                        size = 3 if kind == 8 else 4
                        found = [(get("f", values + 4 * (times + r))[0], get(f"{size}f", values + 4 * (where + size * r))) for r in range(rows)]
                        (move.places if kind == 8 else move.turns)[bone] = [(t, tuple(v * scale for v in spot)) for t, spot in found] if kind == 8 else found
                for child in range(get("I", node + 76)[0]):
                    walk(get("I", get("I", node + 72)[0] + 4 * child)[0])
            walk(get("I", start + 72)[0])
        scale, model = scale * get("f", 164)[0], text(168, 64)
    return out


def from_text(name, body, scale):
    number = lambda key, other: float(m[1]) if (m := re.search(rf"(?mi)^\s*{key}\s+([\d.]+)", body)) else other
    move = Move(name, number("length", 1.0), number("transtime", 0.25), events=[(float(t), e.lower()) for t, e in re.findall(r"(?mi)^\s*event\s+([\d.]+)\s+(\S+)", body)])
    for bone, inside in re.findall(r"(?ims)^\s*node\s+\S+\s+(\S+)[^\n]*\n(.*?)^\s*endnode", body):
        for key, what in IN_TEXT.items():
            if m := re.search(rf"(?mi)^\s*{key}\b[^\n]*\n[^\n]*\n\s*[-\d.]", inside):  # more than one row of it
                move.other.setdefault(bone.lower(), set()).add(what)
        for key, size in (("orientation", 4), ("position", 3)):
            rows = []
            if m := re.search(rf"(?mi)^\s*{key}key\b[^\n]*\n", inside):
                for row in inside[m.end():].split("\n"):
                    try:
                        values = tuple(map(float, row.split()))
                    except ValueError:
                        break
                    if len(values) != size + 1:
                        break
                    rows.append(values)
            elif m := re.search(rf"(?mi)^\s*{key}\s+([^\n]+)", inside):
                rows = [(0.0, *map(float, m[1].split()[:size]))]
            if rows and size == 3:
                move.places[bone.lower()] = [(r[0], tuple(v * scale for v in r[1:])) for r in rows]
            elif rows:
                move.turns[bone.lower()] = [(r[0], around(r[1:])) for r in rows]
    return move


def around(values):
    """x y z angle -> quaternion"""
    x, y, z, angle = values
    long, half = math.hypot(x, y, z) or 1, math.sin(angle / 2)
    return x / long * half, y / long * half, z / long * half, math.cos(angle / 2)


def changed(move, bones, spec):
    """The donor's movement with more on top. spec: {"seconds": 2, "bones": {bone: [[time, x, y, z], ...]}, "lift": [[time, x, y, z], ...]}, degrees and meters"""
    by_name = {b.name: b for b in bones}
    seconds = float(spec.get("seconds") or (2.0 if move.name in FREE and move.long < 0.2 else move.long))
    if not 0.05 <= seconds <= 30:
        raise ValueError("seconds is 0.05 to 30")
    if move.name not in FREE and abs(seconds - move.long) > 0.01:
        raise ValueError(f"The game times {move.name} itself: it takes {move.long:.2f} s. Leave out seconds, and put the times between 0 and {move.long:.2f}")
    pace = seconds / move.long if move.long else 1
    new = Move(move.name, seconds, move.blend, *({b: [(t * pace, v) for t, v in keys] for b, keys in kept.items()} for kept in (move.turns, move.places)),
               [(t * pace, e) for t, e in move.events])
    if spec.get("alone"):  # nothing of the donor's movement, only its pose while it stands still
        new.turns, new.places = {}, {}
    wanted = {}
    for name, keys in (spec.get("bones") or {}).items():
        hits = [n for n in by_name if n == name.lower()] or [n for n in by_name if name.lower() in n]
        if len(hits) != 1:
            raise ValueError(f"{'No' if not hits else 'More than one'} bone fits {name!r}: {', '.join(hits or by_name)}")
        wanted[hits[0]] = checked(keys, seconds, name)
    for name, keys in wanted.items():
        bone, above, over = by_name[name], (0.0, 0.0, 0.0, 1.0), by_name[name].above
        chain = []
        while over:
            chain.append(over.turn)
            over = over.above
        for turn in reversed(chain):
            above = product(above, turn)
        old = new.turns.get(name) or [(0.0, bone.turn)]
        extra = [(t, degrees(*v)) for t, v in dense(keys, seconds)]
        times = sorted({round(t, 3) for t, _ in (*old, *extra)})
        new.turns[name] = [(t, product(product(product(back(above), at(extra, t, between)), above), at(old, t, between))) for t in times]
    if lift := spec.get("lift"):
        keys, main = checked(lift, seconds, "lift"), next(b for b in bones if b.above is bones[0] and any(c.above is b for c in bones))
        old = new.places.get(main.name) or [(0.0, main.here)]
        times = sorted({round(t, 3) for t, _ in (*old, *keys)})
        new.places[main.name] = [(t, tuple(a + b for a, b in zip(at(old, t, line), at(keys, t, line)))) for t in times]
    return new


def checked(keys, seconds, name):
    keys = [[0, *keys]] if len(keys) == 3 and not isinstance(keys[0], (list, tuple)) else keys
    if not all(isinstance(k, (list, tuple)) and len(k) == 4 for k in keys):
        raise ValueError(f"{name}: a row for each moment, [time, x, y, z], or one [x, y, z] for all the time")
    if any(not 0 <= k[0] <= seconds + 0.001 for k in keys):
        raise ValueError(f"{name}: the times are 0 to {seconds:g} s")
    return sorted((float(k[0]), tuple(map(float, k[1:]))) for k in keys)


def of_file(path, bones):
    """{name: Move} of the empties bone_... that were moved in Blender. The name of the action says which movement it is: walk, idle, attack"""
    names, out = {f"bone_{b.name}": b for b in bones}, {}
    for title, (long, found) in glb.animations(path).items():
        move = Move(title, max(long, 0.05))
        for thing, both in found.items():
            bone = names.get(re.sub(r"\.\d+$", "", thing.lower()))
            if bone is None:
                continue
            first = bone is bones[0]
            for t, (a, b, c, w) in both.get("turn", ()):  # the root was turned around for Blender
                move.turns.setdefault(bone.name, []).append((t, (b, -a, -w, c) if first else (a, b, c, w)))
            for t, (x, y, z) in both.get("place", ()):
                move.places.setdefault(bone.name, []).append((t, (-x, -y, z) if first else (x, y, z)))
        if move.turns or move.places:
            out[title.lower().strip()] = move
    return out


def fit(move, before):
    """Makes a new movement keep what the game counts on: the donor's length and events, and a loop without a jump. -> what was changed"""
    said = []
    if move.name not in FREE and abs(move.long - before.long) > 0.01:
        pace = before.long / move.long if move.long else 1
        for kept in (move.turns, move.places):
            for bone, keys in kept.items():
                kept[bone] = [(t * pace, v) for t, v in keys]
        said.append(f"{move.name} takes {before.long:.2f} s as the donor's, not {move.long:.2f} s, since the game times it")
        move.long, move.events = before.long, list(before.events)
    if move.name in LOOPS:
        jumped = []
        for kept, far in ((move.turns, lambda a, b: 1 - abs(sum(x * y for x, y in zip(a, b)))), (move.places, lambda a, b: math.dist(a, b) / 50)):
            for bone, keys in kept.items():
                if len(keys) > 1 and far(keys[0][1], keys[-1][1]) > 0.0005:
                    before_end = [k for k in keys if k[0] < move.long * 0.85] or keys[:1]
                    kept[bone] = [*before_end, (move.long, keys[0][1])]
                    jumped.append(bone)
        if jumped:
            said.append(f"{move.name} goes back to its beginning at the end, so that it can repeat ({', '.join(jumped[:6])})")
    return said


def compatible(text, code, bones, base, size):
    """Reads a finished model like the game does and compares it with its donor. Raises what is wrong."""
    wrong, head, rest = [], text.split("beginmodelgeom")[0], text.split("endmodelgeom")[1]
    called = lambda b: code if b is bones[0] else b.name
    above = {called(b): called(b.above) if b.above else "null" for b in bones}
    nodes = dict(re.findall(r"(?m)^node \S+ (\S+)\n  parent (\S+)", text.split("beginmodelgeom")[1].split("endmodelgeom")[0]))
    wrong += [f"the bone {b} is not where it belongs" for b, p in above.items() if nodes.get(b, "?").lower() != p]
    older = re.search(r"(?mi)^setsupermodel \S+ (\S+)", head)[1].lower()
    donor, own = of_donor(base), {}
    for name, body in re.findall(r"(?ms)^newanim (\S+) \S+\n(.*?)^doneanim", rest):
        own[name] = move = from_text(name, body, 1.0)
        if name not in donor:
            wrong.append(f"{name} is no movement of {base}")
            continue
        if sorted(e for _, e in move.events) != sorted(e for _, e in donor[name].events):
            wrong.append(f"{name} lost its events")
        if name not in FREE and abs(move.long - donor[name].long) > 0.01:
            wrong.append(f"{name} has another length")
        tree = dict(re.findall(r"(?m)^  node \S+ (\S+)\n    parent (\S+)", body))
        if {b: p.lower() for b, p in tree.items()} != above:
            wrong.append(f"{name} has other bones than the donor")
        for bone, keys in [*move.turns.items(), *move.places.items()]:
            times = [t for t, _ in keys]
            if times != sorted(times) or times[0] < 0 or times[-1] > move.long + 0.001 or not all(math.isfinite(v) for _, value in keys for v in value):
                wrong.append(f"{name}: the times of {bone} are out of order")
    if missing := set(donor) - set(own) - set(of_donor(older)):
        wrong.append(f"these movements would be missing: {', '.join(sorted(missing))}")
    if wrong:
        raise ValueError("The monster would not be compatible with the game, so nothing was made: " + "; ".join(wrong[:12]))
    return len(donor), len(own)


def as_text(move, bones, code, size):
    """The animation in the text of a model, where the root is called code"""
    called = lambda b: code if b is bones[0] else b.name
    out = [f"newanim {move.name} {code}", f"  length {move.long:.4f}", f"  transtime {move.blend:.3f}", f"  animroot {code}", *(f"  event {t:.4f} {e}" for t, e in move.events)]
    for bone in bones:
        out += [f"  node dummy {called(bone)}", f"    parent {called(bone.above) if bone.above else 'NULL'}"]
        if keys := move.places.get(bone.name):
            out += ["    positionkey", *("      {:.4f} {:.5f} {:.5f} {:.5f}".format(t, *(v * size for v in spot)) for t, spot in keys), "    endlist"]
        if keys := move.turns.get(bone.name):
            out += ["    orientationkey", *("      {:.4f} {:.6f} {:.6f} {:.6f} {:.6f}".format(t, *axis(q)) for t, q in keys), "    endlist"]
        out.append("  endnode")
    return "\n".join([*out, f"doneanim {move.name} {code}"])


def axis(q):
    x, y, z, w = q if q[3] >= 0 else tuple(-v for v in q)
    long = math.sqrt(x * x + y * y + z * z)
    return (x / long, y / long, z / long, 2 * math.atan2(long, w)) if long > 1e-7 else (0.0, 0.0, 0.0, 0.0)


def posed(parts, bones, move, time, names=None):
    """The parts as they are at a moment of the animation. names: {bone of the parts: bone of the skeleton}"""
    now, still = {}, {}
    for bone in bones:  # those above come first
        here = at(move.places[bone.name], time, line) if move.places.get(bone.name) else bone.here
        turn = at(move.turns[bone.name], time, between) if move.turns.get(bone.name) else bone.turn
        for store, spot, q in ((now, here, turn), (still, bone.here, bone.turn)):
            if bone.above:
                p0, q0 = store[bone.above.name]
                spot, q = tuple(a + b for a, b in zip(p0, rotated(spot, q0))), product(q0, q)
            store[bone.name] = spot, q

    def place(spot, links):
        out = [0.0, 0.0, 0.0]
        for name, much in links.items():
            name = (names or {}).get(name, name)
            (p0, q0), (p1, q1) = still[name], now[name]
            moved = rotated(rotated(tuple(a - b for a, b in zip(spot, p0)), back(q0)), q1)
            for n in range(3):
                out[n] += much * (moved[n] + p1[n])
        return tuple(out)
    result = []
    for part in parts:
        new = part.moved(lambda p: p)
        new.spots = [place(p, links) for p, links in zip(part.spots, part.links)]
        result.append(new)
    return result


def film(parts, bones, shown, names=None, turned=None, side=170, across=6, most=8, view=(40, 12)):
    """Every movement as a row of pictures, from its beginning to its end"""
    from PIL import Image, ImageDraw
    shown = list(shown.values())[:most]
    page = Image.new("RGB", (side * across, (side + 14) * len(shown)), "#20242e")
    view, pen = glb.angle(*view), ImageDraw.Draw(page)
    for y, move in enumerate(shown):
        row = [posed(parts, bones, move, move.long * n / (across - 1), names) for n in range(across)]
        row = [[p.moved(turned) for p in now] for now in row] if turned else row
        spots = [view(p) for now in row for part in now for p in part.spots[::3]]
        frame = min(p[0] for p in spots), max(p[0] for p in spots), min(p[1] for p in spots), max(p[1] for p in spots)
        for x, now in enumerate(row):
            page.paste(glb.draw(now, (side - 6, side - 6), view, back="#343a48", frame=frame), (x * side + 3, y * (side + 14) + 16))
            pen.text((x * side + 6, y * (side + 14) + 3), f"{move.name} {move.long * x / (across - 1):.2f} s", fill="#ffffff")
    return page


def places_at(bones, move, time):
    """{bone: (where it is, how it is turned)} in the whole creature at a moment"""
    now = {}
    for bone in bones:
        here = at(move.places[bone.name], time, line) if move.places.get(bone.name) else bone.here
        turn = at(move.turns[bone.name], time, between) if move.turns.get(bone.name) else bone.turn
        if bone.above:
            p0, q0 = now[bone.above.name]
            here, turn = tuple(a + b for a, b in zip(p0, rotated(here, q0))), product(q0, turn)
        now[bone.name] = here, turn
    return now


def ends(bones):
    """A few corners of each bone's own body, as the bone sees them: enough to know where it reaches"""
    out = {}
    for bone in bones:
        own = [bone.inside(p) for p in bone.spots]
        if own:
            out[bone.name] = list({p for i in range(3) for p in (min(own, key=lambda q: q[i]), max(own, key=lambda q: q[i]))})
    return out


def widest(move):
    """-> ({bone: (degrees, when)}, (the most degrees a second, bone, when), {bone: meters it slides})"""
    turns, fastest = {}, (0.0, "", 0.0)
    for bone, keys in move.turns.items():
        much, when = max((apart(keys[0][1], q), t) for t, q in keys)
        if much > 1:
            turns[bone] = much, when
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t1 - t0 > 0.004:
                fastest = max(fastest, (apart(a, b) / (t1 - t0), bone, t0))
    slides = {bone: max(math.dist(keys[0][1], p) for _, p in keys) for bone, keys in move.places.items()}
    return turns, fastest, {b: d for b, d in slides.items() if d > 0.005}


def apart(a, b):
    """Degrees between two turns. The two ways to write the same turn are the same"""
    return math.degrees(2 * math.atan2(math.sqrt(sum(v * v for v in product(back(a), b)[:3])), abs(product(back(a), b)[3])))


def measured(bones, move, steps=24):
    """What a movement does: {"turns": {bone: (degrees, when)}, "low": how low it gets at each step, "stride", "travel", "fastest": (degrees a second, bone, when)}"""
    steps = max(4, min(steps, math.ceil(move.long * 30)))
    corners, times = ends(bones), [move.long * n / steps for n in range(steps + 1)]
    frames, reach = [], []
    for t in times:
        now = places_at(bones, move, t)
        frames.append(now)
        reach.append({b: [tuple(a + c for a, c in zip(now[b][0], rotated(p, now[b][1]))) for p in some] for b, some in corners.items()})
    turns, fastest, slides = widest(move)
    low = [min((p[2] for some in frame.values() for p in some), default=0) for frame in reach]
    stride = 0.0  # how far the feet that stand on the ground go back under it: so far it has to get
    for one, two in zip(reach, reach[1:]):
        ground = min((p[2] for some in one.values() for p in some), default=0)
        steps_ = [q[1] - p[1] for b in one for p, q in zip(one[b], two[b]) if p[2] < ground + 0.06 and q[2] < ground + 0.08]
        if steps_:
            stride -= sorted(steps_)[len(steps_) // 2]
    root = [f[bones[min(1, len(bones) - 1)].name][0] for f in frames]
    return {"turns": turns, "low": low, "stride": stride, "travel": max(math.dist(root[0], p) for p in root), "fastest": fastest, "slides": slides}


def jerk(name, bone, time, speed):
    return (f"CHECK {name}: {bone} jerks at {time:.2f} s ({speed:.0f} degrees a second). Give it more time; if it was keyframed in Blender as quaternions, the keys "
            "changed their sign there: use q.make_compatible(the key before), or rotation_mode XYZ.")


def wrong(bones, move, before=None, loops=None):
    """What everybody would see is wrong with it, without what the movement before had already: some of the game's own snap, too"""
    import motionsense
    known = {(one.kind, one.bone) for one in (motionsense.faults(bones, before, loops) if before else ())}
    return [f"CHECK {move.name}: {one.said}." for one in motionsense.faults(bones, move, loops) if (one.kind, one.bone) not in known]


def judged(bones, move, before, tall):
    """A new movement against the donor's -> ([what looks wrong], its stride as a part of the donor's or None)"""
    new, old, out = measured(bones, move), measured(bones, before), []
    when = lambda n: f"{move.long * n / (len(new['low']) - 1):.2f} s"
    deep, high = min(old["low"]) - min(new["low"]), min(new["low"]) - max(old["low"])
    if deep > 0.05 * tall:
        out.append(f"CHECK {move.name}: at {when(new['low'].index(min(new['low'])))} it is {deep:.2f} m deeper in the ground than the donor. Lift it, or bend the legs.")
    if high > 0.05 * tall:
        out.append(f"CHECK {move.name}: its feet are never on the ground, {high:.2f} m too high.")
    speed, bone, at_ = new["fastest"]
    if speed > max(1500, 1.3 * old["fastest"][0]):
        out.append(jerk(move.name, bone, at_, speed))
    out += [line for line in wrong(bones, move, before) if not any(f": {bone} jerks" in one and line.startswith(f"CHECK {move.name}: {bone} ") for one in out)]
    steps = move.name in ("cwalk", "crun", "walk", "run") and old["stride"] > 0.15 * tall  # what flies or glides has no feet to judge
    part = new["stride"] / old["stride"] if steps else 1
    if part < -0.1:
        out.append(f"CHECK {move.name}: its feet push forward while they stand on the ground, so it seems to walk backwards. Turn the movement around, or the model: in Blender its front is -y.")
    elif part < 0.1:  # taken for its way, it would walk on the spot
        out.append(f"CHECK {move.name}: its feet hardly push back, {max(0.0, new['stride']):.2f} m in one round and the donor's {old['stride']:.2f} m, so it slides over the ground. Let them step further.")
    if part < 0.1:
        part = 1
    return out, part if abs(part - 1) > 0.04 else None


def plain(name):
    return next((word for word, names in NAMES.items() if name in names), "")


def studied(bones, found, wanted=None):
    """In words: every movement of a model, or all about the wanted ones"""
    out = []
    if not wanted:
        for name, move in found.items():
            turns, _, slides = widest(move)
            most = [f"{b} {d:.0f}°" for b, (d, _) in sorted(turns.items(), key=lambda x: -x[1][0])[:3]]
            most += [f"{b} slides {d:.2f} m" for b, d in sorted(slides.items(), key=lambda x: -x[1])[:2]]
            most += [f"{b}: {', '.join(sorted(what))}" for b, what in list(move.other.items())[:3]]
            events = ", ".join(f"{e} at {t:.2f}" for t, e in move.events[:4])
            out.append(f"{name}{f' ({plain(name)})' if plain(name) else ''}: {move.long:.2f} s, {'holds a pose' if move.long < 0.05 else 'repeats' if name in LOOPS or name in ('default', 'on') else 'once'}"
                       + (f", {events}" if events else "") + ("; " + ", ".join(most) if most else "" if move.long < 0.05 else "; nothing moves"))
        return out
    for name in wanted:
        move, seen = found[name], measured(bones, found[name])
        moving = [(b, v) for b, v in seen["turns"].items() if v[0] >= 4]
        out.append(f"{name}{f' ({plain(name)})' if plain(name) else ''}: {move.long:.2f} s, blends in over {move.blend:.2f} s.")
        if move.events:
            out.append("Moments: " + ", ".join(f"{e} at {t:.2f} s ({100 * t / move.long if move.long else 0:.0f} %)" for t, e in move.events))
        out.append("In the order in which they reach their widest turn: " + (", ".join(f"{b} {d:.0f}° at {t:.2f}" for b, (d, t) in sorted(moving, key=lambda x: x[1][1])[:24]) or "nothing turns"))
        if seen["slides"] or move.other:
            out.append("Slides: " + (", ".join(f"{b} {d:.2f} m" for b, d in sorted(seen["slides"].items(), key=lambda x: -x[1])[:10]) or "nothing")
                       + "".join(f". {b}: {', '.join(sorted(what))}" for b, what in list(move.other.items())[:10]))
        out.append(f"Lowest spot {min(seen['low']):.2f} to {max(seen['low']):.2f} m, the body travels {seen['travel']:.2f} m, "
                   f"fastest {seen['fastest'][1] or 'nothing'} with {seen['fastest'][0]:.0f} degrees a second at {seen['fastest'][2]:.2f} s."
                   + "".join(f" {one}" for one in wrong(bones, move))
                   + (f" The feet push back {seen['stride']:.2f} m in one round: {seen['stride'] / move.long:.2f} m/s." if name in ("cwalk", "crun", "walk", "run") and move.long else ""))
    return out
