"""Placeables that move: objects of a .glb that turn, slide, glow or fade, as the states the game knows: always, open and closed, on and off, hit, destroyed"""
import math
import re
from pathlib import Path

import allowed
import glb
import hakbox
import modelbox
import moves
import voices
from modelbox import game
from monsters import Bone
from tilemix import rotated

STILL = 1 / 30  # s: how long the game's own states last that only stand there
WORDS = {"idle": "default", "always": "default", "default": "default", "open": "open", "switch": "switch", "on": "on"}
SCRIPTS = {"open": "x2_plc_used_opn", "on": "x2_plc_used_act"}  # of the game: the first click opens or switches on, the next closes or switches off
SIDES = {"left": (0, 0), "right": (0, 1), "front": (1, 0), "back": (1, 1), "bottom": (2, 0), "top": (2, 1)}
NOTHING = (0.0, 0.0, 0.0, 1.0)


class Thing:
    """An object that moves. spot, turn: where it stands in the whole; above: the moving object it is on; mesh: its [Part]"""
    def __init__(self, name, bone, spot, turn, above):
        self.name, self.bone, self.spot, self.turn, self.above, self.glow, self.fade = name, bone, spot, turn, above, {}, {}


def movers(path, wanted):
    """The names of the objects that move, with what is on them"""
    nodes = glb.nodes(path)
    named = {find(nodes, name) for spec in (wanted or {}).values() if isinstance(spec, dict) for what in ("parts", "slide", "glow", "fade")
             for name in (spec.get(what) or ()) if isinstance(spec.get(what), dict)} | {n for _, both in glb.animations(path).values() for n in both if n in nodes}
    return sorted({n for name in named for n in family(nodes, name)})


def built(path, wanted, scale, shift):
    """-> ([Thing], {name of an object: Thing it moves with}, {state: Move} from Blender)"""
    nodes, drawn = glb.nodes(path), {}
    for title, both in glb.animations(path).items():
        word = re.sub(r"[._ ]?\d+$", "", title.lower().strip())
        if word not in WORDS:
            raise ValueError(f"The file has a movement {title!r}. A placeable knows: idle, open, switch, on. Name the action and its NLA track so")
        drawn[word] = both
    hinges = {find(nodes, name): where for name, where in (wanted.get("hinges") or {}).items()}
    named = {find(nodes, name) for spec in wanted.values() if isinstance(spec, dict) for what in ("parts", "slide", "glow", "fade")
             for name in (spec.get(what) or ()) if isinstance(spec.get(what), dict)}
    named |= {n for _, both in drawn.values() for n in both} | set(hinges)
    order, things, with_ = [n for n in nodes if n in named], {}, {}
    put = lambda p: tuple(v * scale + d for v, d in zip(p, shift))
    used = set()
    for name in order:  # the ones above come first in nodes
        over = nodes[name].above
        while over and over not in things:
            over = nodes[over].above
        code = re.sub(r"\W+", "_", name.lower(), flags=re.A)[:24] or "part"
        while code in used:
            code += "x"
        used.add(code)
        node, where = nodes[name], hinges.get(name)
        if isinstance(where, str):
            words = where.lower().replace(",", " ").split()
            corners = [p for part in glb.read(path) if part.name in family(nodes, name) for p in part.spots]
            if not corners or not words or any(w not in (*SIDES, "middle") for w in words):
                raise ValueError(f"The hinge of {name} is a spot [x, y, z] in meters, or sides such as 'back bottom': {', '.join(SIDES)}, middle")
            box = [(min(p[i] for p in corners), max(p[i] for p in corners)) for i in range(3)]
            where = [sum(b) / 2 for b in box]
            for word in words:
                if word != "middle":
                    axis, end = SIDES[word]
                    where[axis] = box[axis][end]
        elif where is not None:
            where = tuple(map(float, where))
        things[name] = Thing(name, code, put(where or node.spot), node.turn, things.get(over))
    for name in nodes:
        over = name
        while over and over not in things:
            over = nodes[over].above
        with_[name] = things.get(over)
    out = {}
    for word, (long, found) in drawn.items():
        move = moves.Move(word, max(long, 0.05))
        for name, both in found.items():
            thing, node, above = things[name], nodes[name], things[name].above
            q0, p0 = (moves.back(above.turn), above.spot) if above else (NOTHING, (0.0, 0.0, 0.0))
            if "turn" in both:  # from inside the object above it to inside the moving one above it
                move.turns[thing.bone] = [(t, moves.product(q0, moves.product(node.over_turn, q))) for t, q in both["turn"]]
            if "place" in both and name not in hinges:
                move.places[thing.bone] = [(t, rotated(tuple(a - b for a, b in zip(put(node.over(p)), p0)), q0)) for t, p in both["place"]]
        out[word] = move
    return list(things.values()), with_, out


def family(nodes, name):
    return {n for n in nodes if n == name or name in above_all(nodes, n)}


def above_all(nodes, name):
    out = []
    while name := nodes[name].above:
        out.append(name)
    return out


def find(nodes, name):
    hits = [n for n in nodes if n.lower() == str(name).lower()] or [n for n in nodes if str(name).lower() in n.lower()]
    if len(hits) != 1:
        raise ValueError(f"{'No' if not hits else 'More than one'} object fits {name!r}. In the file: {', '.join(hits or nodes)}")
    return hits[0]


def by_numbers(word, spec, things, bones):
    """{"seconds": 1, "parts": {object: rows of time and degrees}, "slide": {object: rows of time and meters}} around Blender's axes -> Move"""
    known = {"seconds", "parts", "slide", "glow", "fade", "even"}
    if strange := set(spec) - known:
        raise ValueError(f"{word}: {', '.join(sorted(strange))}? A movement has {', '.join(sorted(known))}")
    find_ = lambda name: next((t for t in things if t.name.lower() == name.lower()), None) or next(t for t in things if name.lower() in t.name.lower())
    rows = [r for what in ("parts", "slide", "glow", "fade") for keys in (spec.get(what) or {}).values() if isinstance(keys, (list, tuple)) for r in keys if isinstance(r, (list, tuple))]
    seconds = float(spec.get("seconds") or max((r[0] for r in rows), default=0) or (4.0 if word in ("idle", "always", "default", "on") else 1.0))
    if not 0.05 <= seconds <= 60:
        raise ValueError(f"{word}: seconds is 0.05 to 60")
    loop, move = WORDS[word] in ("default", "on"), moves.Move(word, seconds)
    even = spec.get("even", loop)
    by_bone = {b.name: b for b in bones}

    def rows_of(keys, name, many):
        if isinstance(keys, (int, float)):
            keys = [keys]
        if not isinstance(keys[0], (list, tuple)):  # only where it ends
            keys = [[seconds, *keys]] if loop and many == 1 or not loop else [[0, *keys]]
            if not loop:
                keys.insert(0, [0, *([0] * many if many == 3 else [1])])
        if any(len(k) != many + 1 for k in keys) or any(not 0 <= k[0] <= seconds + 0.001 for k in keys):
            raise ValueError(f"{word}, {name}: rows of time and {many} number{'s' * (many > 1)}, the times 0 to {seconds:g} s")
        return sorted((float(k[0]), tuple(map(float, k[1:]))) for k in keys)
    for name, keys in (spec.get("parts") or {}).items():
        thing, keys = find_(name), rows_of(keys, name, 3)
        above = thing.above.turn if thing.above else NOTHING
        here, turn = by_bone[thing.bone].turn, lambda v: moves.degrees(-v[0], v[1], v[2])
        move.turns[thing.bone] = [(t, moves.product(moves.product(moves.product(moves.back(above), turn(v)), above), here)) for t, v in moves.dense(keys, seconds, even)]
    for name, keys in (spec.get("slide") or {}).items():
        thing, keys = find_(name), rows_of(keys, name, 3)
        above, here = thing.above.turn if thing.above else NOTHING, by_bone[thing.bone].here
        move.places[thing.bone] = [(t, tuple(a + b for a, b in zip(here, rotated(v, moves.back(above))))) for t, v in moves.dense(keys, seconds, even, 1e9)]
    for what, many in (("glow", 3), ("fade", 1)):
        for name, keys in (spec.get(what) or {}).items():
            if what == "glow" and isinstance(keys, (list, tuple)) and len(keys) == 3 and not isinstance(keys[0], (list, tuple)) and not loop:
                keys = [[0, 0, 0, 0], [seconds, *keys]]
            keys = rows_of(keys, name, many)
            if any(not 0 <= v <= 1 for _, vs in keys for v in vs):
                raise ValueError(f"{word}, {name}: {what} is 0 to 1")
            getattr(find_(name), what)[word] = keys
    return move


def still(name, bones, move=None, time=0.0, seconds=STILL, blend=0.25):
    """Every part where it is at one moment of a movement"""
    out = moves.Move(name, seconds, blend)
    for b in bones[1:]:
        out.turns[b.name] = [(0.0, moves.at(move.turns[b.name], time, moves.between) if move and b.name in move.turns else b.turn)]
        out.places[b.name] = [(0.0, moves.at(move.places[b.name], time, moves.line) if move and b.name in move.places else b.here)]
    return out


def filled(name, move, bones, backwards=False, blend=0.0):
    """The movement with every part in it, so that none stays as the state before has left it"""
    out = still(name, bones, move, 0.0, move.long, blend)
    for new, old in ((out.turns, move.turns), (out.places, move.places)):
        for bone, keys in old.items():
            new[bone] = [(move.long - t, v) for t, v in reversed(keys)] if backwards else list(keys)
    return out


def crossing(name, bones, one, other, seconds=0.4):
    """From one pose to another"""
    a, b = still(name, bones, *one), still(name, bones, *other)
    out = moves.Move(name, seconds, 0.0)
    for new, first, last in ((out.turns, a.turns, b.turns), (out.places, a.places, b.places)):
        for bone in first:
            new[bone] = [(0.0, first[bone][0][1])] + ([(seconds, last[bone][0][1])] if last[bone] != first[bone] else [])
    return out


def states(given, bones, high, breaks):
    """{the game's name: (Move, the wanted movement it shows, which way: forward, backward, or the moment it stands at)}"""
    out = {}
    idle, opens, switch, on = (given.get(k) for k in ("default", "open", "switch", "on"))
    out["default"] = (filled("default", idle, bones), "default", 1) if idle else (still("default", bones, opens or switch), "open" if opens else "switch" if switch else "on" if on else None, 0.0)
    if opens:
        out |= {"close": (still("close", bones, opens), "open", 0.0), "close2open": (filled("close2open", opens, bones), "open", 1),
                "open": (still("open", bones, opens, opens.long), "open", opens.long), "open2close": (filled("open2close", opens, bones, True), "open", -1)}
    if switch or on:
        first = (switch, 0.0) if switch else (None, 0.0)
        if switch:
            out |= {"off2on": (filled("off2on", switch, bones), "switch", 1), "on2off": (filled("on2off", switch, bones, True), "switch", -1)}
        else:
            out |= {"off2on": (crossing("off2on", bones, first, (on, 0.0)), "on", 0.0), "on2off": (crossing("on2off", bones, (on, 0.0), first), None, 0.0)}
        out["off"] = still("off", bones, *first), "switch" if switch else None, 0.0
        if on and switch:  # what the switch turned stays so while the loop runs
            turned = filled("on", on, bones, blend=0.25)
            end = still("on", bones, switch, switch.long)
            turned.turns |= {b: k for b, k in end.turns.items() if b not in on.turns}
            turned.places |= {b: k for b, k in end.places.items() if b not in on.places}
            out["on"] = turned, "on", 1
        else:
            out["on"] = (filled("on", on, bones, blend=0.25), "on", 1) if on else (still("on", bones, switch, switch.long), "switch", switch.long)
    if breaks:  # as the game's own chests: a shake, and gone under the ground
        whole = bones[1]
        shake = still("damage", bones, None, 0.0, 0.2)
        shake.turns[whole.name] = [(0.0, NOTHING), (0.05, moves.degrees(1.5, 1, 0)), (0.12, moves.degrees(-1.2, -1, 0)), (0.2, NOTHING)]
        shake.places[whole.name] = [(0.0, whole.here), (0.05, (0, 0, 0.02)), (0.2, whole.here)]
        die, dead = still("die", bones, None, 0.0, 0.25, 0.0), still("dead", bones, None, 0.0, STILL, 0.0)
        die.turns[whole.name] = [(0.0, NOTHING), (0.25, moves.degrees(4, 3, 0))]
        die.places[whole.name], dead.places[whole.name] = [(0.0, whole.here), (0.25, (0, 0, -high * 1.1))], [(0.0, (0, 0, -high * 1.1))]
        dead.turns[whole.name] = [(0.0, moves.degrees(4, 3, 0))]
        out |= {"damage": (shake, None, 0.0), "die": (die, None, 0.0), "dead": (dead, None, 0.0)}
    return out


def values(keys, plain, state, word, way, long):
    """Glow or fading in one state. keys: {wanted movement: rows}"""
    if word not in keys:
        if state == "on2off" and "on" in keys and "switch" not in keys:
            return [(0.0, keys["on"][0][1]), (long, plain)]
        if state == "on" and "switch" in keys:
            return [(0.0, keys["switch"][-1][1])]
        return [(0.0, plain)]
    rows = keys[word]
    if state == "off2on" and word == "on":
        return [(0.0, plain), (long, rows[0][1])]
    if state == "default" and word == "on":
        return [(0.0, plain)]
    if way == 1:
        return rows
    if way == -1:
        return [(long - t, v) for t, v in reversed(rows)]
    return [(0.0, moves.at(rows, way, moves.line))]


def first_of(keys, other):
    """How it is before anything happened"""
    return next((keys[word][0][1] for word in ("open", "switch") if word in keys), other)


def moving(code, parts, path, wanted, scale, shift, high, breaks):
    """-> ([nodes of the model as text], [its animations as text], parts with links, bones, {state: Move}, [what to say], function that makes the nodes)"""
    wanted = {k.lower().strip(): v for k, v in (wanted or {}).items()}
    if strange := set(wanted) - set(WORDS) - {"hinges"}:
        raise ValueError(f"No movement {', '.join(sorted(strange))!r}. A placeable knows: idle (all the time), open (from closed to open), switch (from off to on), "
                         "on (a loop while it is on), and hinges")
    things, with_, drawn = built(path, wanted, scale, shift)
    root = Bone(code, None, (0.0, 0.0, 0.0), NOTHING)
    whole = Bone(f"{code}_all", root, (0.0, 0.0, 0.0), NOTHING)
    bones, by_thing = [root, whole], {}
    for t in things:
        p0, q0 = (t.above.spot, moves.back(t.above.turn)) if t.above else ((0.0, 0.0, 0.0), NOTHING)
        by_thing[t.name] = Bone(t.bone, by_thing[t.above.name] if t.above else whole, rotated(tuple(a - b for a, b in zip(t.spot, p0)), q0), moves.product(q0, t.turn))
        bones.append(by_thing[t.name])
    given, said = {}, []
    for word, spec in wanted.items():
        if word != "hinges":
            given[WORDS[word]] = by_numbers(WORDS[word] if word in ("idle", "always") else word, spec, things, bones)
    for word, move in drawn.items():
        given.setdefault(WORDS[word], move)
    for word in ("default", "on"):
        if word in given:
            said += closed(given[word])
    for word, move in given.items():
        speed, bone, time = moves.widest(move)[1]
        if speed > 1500:
            said.append(moves.jerk(move.name, bone, time, speed))
    made = states(given, bones, high, breaks)
    grouped = {}
    for part in parts:
        thing = with_.get(part.name)
        part.links = [{thing.bone if thing else whole.name: 1.0}] * len(part.spots)
        grouped.setdefault((thing.bone if thing else whole.name), []).append(part)
    return bones, grouped, made, {t.bone: t for t in things}, said


def closed(move):
    """A loop has to end as it begins, or it jumps. Full turns do."""
    jumped = []
    for kept, far in ((move.turns, lambda a, b: 1 - abs(sum(x * y for x, y in zip(a, b)))), (move.places, lambda a, b: math.dist(a, b) / 50)):
        for bone, keys in kept.items():
            if len(keys) > 1 and far(keys[0][1], keys[-1][1]) > 0.0005:
                kept[bone] = [*([k for k in keys if k[0] < move.long * 0.85] or keys[:1]), (move.long, keys[0][1])]
                jumped.append(bone)
    return [f"{move.name} goes back to its beginning at the end, so that it can repeat ({', '.join(jumped)})."] if jumped else []


def turned_for_text(b):
    return "  position " + " ".join(f"{v:.5f}" for v in b.here) + "\n  orientation " + " ".join(f"{v:.6f}" for v in moves.axis(b.turn))


def written(code, bones, grouped, made, by_bone, picture_of):
    """-> (nodes of the model, its animations) as text"""
    nodes = [f"node dummy {b.name}\n  parent {code if b.above is bones[0] else b.above.name}\n{turned_for_text(b)}\nendnode" for b in bones[1:]]
    lit, n = [], 0
    for b in bones[1:]:
        inside = lambda p, b=b: b.inside(p)
        ways = []
        over = b
        while over:
            ways.insert(0, moves.back(over.turn))
            over = over.above

        def direction(v, ways=tuple(ways)):
            for q in ways:
                v = rotated(v, q)
            return v
        for part in modelbox.together(grouped.get(b.name, ())):
            local = part.moved(inside, direction)
            local.links = None
            name, text = f"{code}_g{n}", None
            text = modelbox.mesh(local, f"{code}_g{n}", b.name, picture_of(part.material))
            thing = by_bone.get(b.name)
            if thing and thing.fade:
                text = text.replace("  render 1\n", "  render 1\n  transparencyhint 1\n" if "transparencyhint" not in text else "  render 1\n", 1)
            if thing and (thing.glow or thing.fade):
                lit.append((name, b.name, thing, (1.0, 1.0, 1.0) if part.material.shines else (0.0, 0.0, 0.0)))
            nodes.append(text)
            n += 1
    films = []
    for state, (move, word, way) in made.items():
        text = moves.as_text(move, bones, code, 1.0)
        more = []
        for name, parent, thing, plain in lit:
            keys = ""
            if thing.glow:
                rows = values(thing.glow, first_of(thing.glow, plain), state, word, way, move.long)
                keys += "\n    selfillumcolorkey\n" + "\n".join("      {:.4f} {:.3f} {:.3f} {:.3f}".format(t, *v) for t, v in rows) + "\n    endlist"
            if thing.fade:
                rows = values(thing.fade, first_of(thing.fade, (1.0,)), state, word, way, move.long)
                keys += "\n    alphakey\n" + "\n".join("      {:.4f} {:.3f}".format(t, *v) for t, v in rows) + "\n    endlist"
            more.append(f"  node trimesh {name}\n    parent {parent}{keys}\n  endnode")
        films.append(text.replace(f"\ndoneanim {move.name} ", "\n" + "\n".join([*more, ""]) + f"doneanim {move.name} ") if more else text)
    return nodes, films


def checked(text, code):
    """Reads the finished model like the game does. Raises what is wrong. -> {state: Move}"""
    wrong, (_, rest) = [], text.split("beginmodelgeom", 1)
    solid, rest = rest.split("endmodelgeom")
    tree = dict(re.findall(r"(?m)^node \S+ (\S+)\n  parent (\S+)", solid))
    found = {}
    for name, body in re.findall(r"(?ms)^newanim (\S+) \S+\n(.*?)^doneanim", rest):
        found[name] = move = moves.from_text(name, body, 1.0)
        for node, parent in re.findall(r"(?m)^  node \S+ (\S+)\n    parent (\S+)", body):
            if tree.get(node) != parent:
                wrong.append(f"{name}: {node} is on {parent}, not on {tree.get(node)}")
        for bone, keys in [*move.turns.items(), *move.places.items()]:
            times = [t for t, _ in keys]
            if times != sorted(times) or times[0] < 0 or times[-1] > move.long + 0.001 or not all(math.isfinite(v) for _, value in keys for v in value):
                wrong.append(f"{name}: the times of {bone} are out of order")

    def same(one, at_one, other, at_other):
        for kept, mix, far in (("turns", moves.between, lambda a, b: 1 - abs(sum(x * y for x, y in zip(a, b)))), ("places", moves.line, math.dist)):
            for bone, keys in getattr(found[one], kept).items():
                if (there := getattr(found[other], kept).get(bone)) and far(moves.at(keys, at_one * found[one].long, mix), moves.at(there, at_other * found[other].long, mix)) > 0.002:
                    wrong.append(f"{bone} jumps from {one} to {other}")
    for one, at_one, other, at_other in (("close2open", 0, "close", 0), ("close2open", 1, "open", 0), ("open2close", 0, "open", 0), ("open2close", 1, "close", 0),
                                         ("off2on", 0, "off", 0), ("off2on", 1, "on", 0), ("on2off", 0, "on", 0), ("on2off", 1, "off", 0), ("on", 0, "on", 1), ("default", 0, "default", 1)):
        if one in found and other in found:
            same(one, at_one, other, at_other)
    for pair in (("open", "close", "close2open", "open2close"), ("on", "off", "on2off", "off2on")):
        if any(p in found for p in pair) and not all(p in found for p in pair):
            wrong.append(f"not all of {', '.join(pair)} are there")
    if wrong:
        raise ValueError("The placeable would not move right in the game, so nothing was made: " + "; ".join(wrong[:12]))
    return found


def sounding(code, title, wanted, table, like):
    """The row of placeableobjsnds.2da for it -> ({file: bytes}, row, what to say)"""
    wanted = {"like": wanted} if isinstance(wanted, str) else dict(wanted)
    label = table.column("Label")
    kind = wanted.pop("like", None) or like
    hits = [n for n, row in enumerate(table.rows) if str(kind).lower() in (str(n), (row[label] or "").lower())]
    if not hits:
        raise ValueError(f"No sounds {kind!r}. There are: {', '.join(row[label] for row in table.rows if row[label])}")
    if not wanted:
        return {}, hits[0], f"It sounds like {table.rows[hits[0]][label]}."
    columns, files, cells = {"open": "Opened", "close": "Closed", "break": "Destroyed", "use": "Used", "locked": "Locked"}, {}, dict(zip(table.columns, table.rows[hits[0]]))
    if strange := set(wanted) - set(columns):
        raise ValueError(f"No sound for {', '.join(sorted(strange))}. A placeable has: {', '.join(columns)}, and like")
    for word, what in wanted.items():
        if f"{str(what).lower()}.wav" in game():
            cells[columns[word]] = str(what).lower()
        else:
            if what not in voices.VOICES and not allowed.file(what):
                raise ValueError(f"{word}: {what!r} is no file, no sound of the game and no voice ({', '.join(voices.VOICES)})")
            name = f"{code}_{word[0]}"
            files[f"{name}.wav"] = voices.made(what, hash_of(code + word), 1.0) if what in voices.VOICES else voices.from_file(what)
            cells[columns[word]] = name
    row = modelbox.put_row(table, "Label", code, {**cells, "Label": code})
    files["placeableobjsnds.2da"] = table.data()
    return files, row, f"Its own sounds ({', '.join(wanted)}), placeableobjsnds.2da row {row}, the others from {table.rows[hits[0]][label]}."


def hash_of(text):
    return sum((n + 1) * ord(c) for n, c in enumerate(text))
