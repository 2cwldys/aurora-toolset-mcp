"""Both hands on the shaft, for whoever wants that for women, dwarves, gnomes and half-orcs, too. All of them get the turns that were worked out for a man, and their shoulders and arms are others. The game has files between
those bodies and the common one, with two-handed blows of their own, and the nearest file counts. Here a movement is worked out for the arms of each such family and goes behind all that such a file holds: not one byte
of the old is touched but the place and the length of its list of movements, and a note at its end says how it was. So it can be taken out again without a trace"""
import math
import re
import struct
from typing import NamedTuple

import hakbox
import modelpack
import modeltext
import moves
import rhythm
import skeletons
import terrain
from gamemodels import rotated
from moves import Bone
from puppet import AHEAD, SIDES, Body, dot, minus, plus, times, unit

SHARED = "a_ba_custom"
FILES = "a_fa.mdl", "a_da.mdl", "a_dfa.mdl"  # those that the game has
PEOPLES = {"h": "human", "e": "elf", "a": "halfling", "g": "gnome", "d": "dwarf", "o": "half-orc"}
BODIES = {f"p{sex}{code}0": f"{people} {who}" for sex, who in (("m", "men"), ("f", "women")) for code, people in PEOPLES.items()}
APPEARANCE = {"d": 0, "e": 1, "g": 2, "a": 3, "o": 5, "h": 6}  # the rows of appearance.2da
THICK = 0.04  # meters: half a hand. Nearer than this it lies on the shaft
LOOKS = 24  # so many moments of a movement are measured
NAMED = r"women|men|humans?|elves|elf|halflings?|gnomes?|dwarves|dwarf|dwarfs|half-?orcs?|orcs?|everybody|everyone|all(?: peoples?| of them)?|others?"
ASKED = re.compile(rf"[\s,;]*(?:\b(?:and|with)\s+)?\bboth hands\s+(?:stay\s+|are\s+)?on the (?:shaft|staff|broom|shovel|axe|rod|flute)\b(?:\s*,?\s*(?:also\s+)?(?:for|on)\s+(?P<who>(?:(?:the|and|also|even|{NAMED})[\s,]*)+))?(?:,?\s*(?:too|as well)\b)?[\s.!]*", re.I)
AWAY = re.compile(r"\W*(?:(?:please\s+)?(?:take|remove|undo|get|drop)\b.*|without\s+)\bboth hands on the shaft\b.*", re.I)
NOTE = re.compile(rb"# both hands on the shaft: (\d+) (\d+) (\d+) (\d+) \| (kept|ours) \| ([^|\n]*) \| ([^\n]*)\n")
BEGINS, ENDS = b"# both hands on the shaft: ", b"# end of both hands on the shaft\n"


class Added(NamedTuple):
    """What was put into such a file here"""
    names: tuple     # ("custom41lp", ...)
    where: str       # where the file came from: "the base game"
    kept: bool       # whether the hak had this file before, so that it goes back into it
    original: bytes  # the file as it was
    moves: list      # [modeltext.Move]


class Kin(NamedTuple):
    """One of these files, and who borrows from it"""
    file: str     # "a_da.mdl"
    people: dict  # {body: its scale from the file up to the body}
    size: float   # how much the common movements are scaled on their way to this file


# ---- words --------------------------------------------------------------------------------------------------------------------
def asked(what):
    """-> (the wish without these words, None or the bodies for which both hands shall be on the shaft)"""
    first = re.search(r"\d+(?:\.\d+)?\s*(?:s(?:ec(?:onds?)?)?)?\s*:(?=\s)", what)  # what is told moment by moment says of hands what it likes
    line, rest = (what[:first.start()], what[first.start():]) if first else (what, "")
    if not (hit := ASKED.search(line)):
        return what, None
    return f"{line[:hit.start()]} {line[hit.end():]}".strip(" :,") + (f" {rest}" if rest else ""), wanted(hit["who"] or "")


def wanted(words):
    """The bodies of these people: "women and dwarves" are all women, and the men of the dwarves"""
    low, out = words.lower(), []
    for body, called in BODIES.items():
        people, sex = called.rsplit(" ", 1)
        plain = {"elf": "el(?:f|ves)", "dwarf": "dwar(?:f|ves|fs)", "half-orc": "(?:half-?)?orcs?"}.get(people, f"{people}s?")
        if re.search(rf"\b(?:{plain}|{sex})\b", low):
            out.append(body)
    return out or [*BODIES]


# ---- who borrows from which file -------------------------------------------------------------------------------------------------
def over_of(data):
    """-> (from which model it borrows, how much that is scaled)"""
    if modelpack.is_ready(data):
        return data[12 + 168:12 + 232].split(b"\0")[0].decode("latin1").lower(), struct.unpack_from("<f", data, 12 + 164)[0]
    head = data.decode("latin1").split("beginmodelgeom")[0]
    find = lambda word, other: hit[1] if (hit := re.search(rf"(?mi)^\s*{word}\s+(?:\S+\s+)?(\S+)\s*$", head)) else other
    return find("setsupermodel", "null").lower(), float(find("setanimationscale", "1"))


def kins(find):
    """[Kin] of the bodies of players. A body that borrows from nothing between itself and the men's own file has none. find(file) -> its bytes or None"""
    between, sizes = {}, {}
    for body in BODIES:
        chain, name = [], body
        while name not in ("null", SHARED) and len(chain) < 12 and (data := find(f"{name}.mdl")):
            over, scale = over_of(data)
            chain.append((name, scale))
            name = over
        if name == SHARED:
            between[body] = chain
    mens = {name for name, _ in between.get("pmh0", ())}
    for body, chain in between.items():
        if len(chain) > 1 and (near := chain[1][0]) not in mens:
            people, _ = sizes.setdefault(near, ({}, math.prod(scale for _, scale in chain[1:])))
            people[body] = chain[0][1]
    return [Kin(f"{name}.mdl", people, size) for name, (people, size) in sizes.items()]


def people_of(kin):
    """In words: "dwarf, gnome and half-orc men" """
    out = []
    for who in ("women", "men"):
        if those := [called.rsplit(" ", 1)[0] for body, called in BODIES.items() if body in kin.people and called.endswith(f" {who}")]:
            out.append(f"{', '.join(those[:-1])}{' and ' if those[1:] else ''}{those[-1]} {who}")
    return " and ".join(out)


# ---- the arms ------------------------------------------------------------------------------------------------------------------
def sized(bones, much):
    out = {}
    for bone in bones:
        out[bone.name] = Bone(bone.name, out.get(bone.above.name) if bone.above else None, times(bone.here, much), bone.turn)
    return [*out.values()]


def middling(bodies):
    """The bones that lie in the middle between those of several bodies. The first one is called as its body is, all others have the same names on all of them"""
    by, out = [{bone.name if bone.above else "": bone for bone in bones} for bones in bodies], {}
    for bone in bodies[0]:
        name, above = bone.name if bone.above else "", bone.above and (bone.above.name if bone.above.above else "")
        if all(name in one for one in by) and (above is None or above in out):
            out[name] = Bone(bone.name, None if above is None else out[above], tuple(sum(one[name].here[n] for one in by) / len(by) for n in range(3)), bone.turn)
    return [*out.values()]


class Arms(Body):
    """The man, but with the arms of others: legs, back and head do what they do on him, and the hands go to where they would be for longer or shorter arms"""
    def __init__(self, man, bones):
        super().__init__(bones)
        self.man = man
        long = lambda body: sum(math.dist((0, 0, 0), body.far(f"r{a}", f"r{b}")) for a, b in (("bicep_g", "forearm_g"), ("forearm_g", "hand_g"), ("hand_g", "hand")))
        self.much = long(self) / long(man)

    @staticmethod
    def shoulders(body):
        return times(plus(body.far("torso_g", "rbicep_g"), body.far("torso_g", "lbicep_g")), 0.5)

    def stands(self, pose):
        world, spots = self.man.stands(pose)
        torso, missing = world["torso_g"], [one for one in self.man.short if "bicep" not in one[0]]
        if pose.holds and pose.guides:
            along = unit(minus(pose.left, pose.right))  # from one moment to the next the hands go other ways than the shaft between them
            along = along if dot(along, pose.holds) > 0 else times(along, -1.0)
            pose = pose._replace(holds=along, guides=along)
        self.short = []
        for n, (side, (short, sign)) in enumerate(SIDES.items()):
            way = minus(minus(getattr(pose, side), spots["torso_g"]), rotated(self.shoulders(self.man), torso))
            goal = plus(plus(spots["torso_g"], rotated(self.shoulders(self), torso)), times(way, self.much))
            self.arm(world, spots, short, sign, goal, (pose.elbows[n], pose.fore[n]), *((pose.holds, pose.fist) if n == 0 else (pose.guides, pose.other)))
        self.short += missing
        return world, spots


def arms_of(kin, man):
    """For all who borrow from this file at once: the game doesn't tell them apart there"""
    return Arms(man, middling([sized(skeletons.skeleton(body)[0], 1 / (scale * kin.size)) for body, scale in kin.people.items()]))


def beside(body, move, scale):
    """How far the left hand is from the shaft in the right one at the worst moment, in meters of the game, when this body does a movement. scale: of the movement on its way to the body"""
    bones, far = skeletons.skeleton(body)[0], 0.0
    move = resized(move, scale)
    for n in range(LOOKS + 1):
        now = moves.places_at(bones, move, move.long * n / LOOKS)
        way, along = minus(now["lhand"][0], now["rhand"][0]), rotated(AHEAD, now["rhand_g"][1])
        far = max(far, math.dist(way, times(along, dot(way, along))))
    return far


def resized(move, much):
    return moves.Move(move.name, move.long, move.blend, move.turns, {bone: [(time, times(spot, much)) for time, spot in keys] for bone, keys in move.places.items()}, list(move.events))


# ---- into the file and out of it -------------------------------------------------------------------------------------------------
def joints(shared):
    """The parts that a movement of the common file names, in small letters"""
    return {name.lower() for name in re.findall(r"(?mi)^\s*node\s+\S+\s+(\S+)", shared.split("beginmodelgeom", 1)[1].split("endmodelgeom", 1)[0])}


def written(move, model, known):
    """The movement for a file that has these parts. known: the parts that the common file has"""
    root, nodes = model.nodes[0], []
    for part in model.nodes:
        name = part.name.lower()
        if part is not root and (name not in known or (part.parent or "").lower() not in {one.name.lower() for one in nodes}):
            continue
        node = modeltext.Node("dummy", part.name, part.parent)
        if keys := move.places.get(name):
            node.tables["positionkey"] = [[time, *spot] for time, spot in keys]
        if keys := move.turns.get(name):
            node.tables["orientationkey"] = [[time, *moves.axis(turn)] for time, turn in keys]
        nodes.append(node)
    if lost := {*move.turns, *move.places} - {node.name.lower() for node in nodes}:
        raise ValueError(f"{model.name}.mdl has no {', '.join(sorted(lost))}, so it isn't the one for people. Nothing was changed.")
    return modeltext.Move(move.name, move.long, move.blend, "rootdummy", [], nodes)


def added(data):
    """What was put into this file here -> Added, or None"""
    if not data:
        return None
    if not modelpack.is_ready(data):
        at = data.rfind(BEGINS)
        end = data.find(ENDS, at)
        if at < 0 or end < 0 or not (hit := NOTE.match(data, at)):
            return None
        names, model = hit[7].decode("latin1").split(), modeltext.from_text(data.decode("latin1"))
        return Added(tuple(names), hit[6].decode("latin1"), hit[5] == b"kept", data[:at] + data[end + len(ENDS):], [move for move in model.moves if move.name.lower() in names])
    if not (hit := NOTE.match(modelpack.beginning(data, 4000))):
        return None
    size, *listed = map(int, hit.groups()[:4])
    raw = 12 + struct.unpack_from("<I", data, 4)[0]
    original = bytearray(data[:12 + size] + data[raw:])
    struct.pack_into("<I", original, 4, size)
    struct.pack_into("<3I", original, 12 + 120, *listed)
    names = hit[7].decode("latin1").split()
    return Added(tuple(names), hit[6].decode("latin1"), hit[5] == b"kept", bytes(original), [move for move in modeltext.from_binary(data).moves if move.name.lower() in names])


def joined(data, new, where, kept):
    """The file with these movements behind all that it has. data: as it was before anything was put into it here, new: [modeltext.Move], kept: whether the hak that gets it had it before"""
    if taken := named(data) & {move.name.lower() for move in new}:
        raise ValueError(f"{where} has a movement {', '.join(sorted(taken))} of its own there")
    says = f"{'kept' if kept else 'ours'} | {where} | {' '.join(move.name.lower() for move in new)}\n".encode("latin1", "replace")
    if not modelpack.is_ready(data):
        at = [hit.start() for hit in re.finditer(rb"(?mi)^[ \t]*donemodel\b", data)]
        if not at:
            raise ValueError(f"the file of {where} has no end, so it is broken")
        name = modeltext.from_text(data.decode("latin1")).name
        return data[:at[-1]] + BEGINS + b"0 0 0 0 | " + says + "\n".join(as_text(move, name) for move in new).encode("latin1") + b"\n" + ENDS + data[at[-1]:]
    size, = struct.unpack_from("<I", data, 4)
    model, file = modeltext.from_binary(data), modelpack.File()
    file.body, file.raw = bytearray(data[12:12 + size]), bytearray(data[12 + size:])
    first, many, room = struct.unpack_from("<3I", file.body, 120)
    seats, numbers = [*struct.unpack_from(f"<{many}I", file.body, first)] if many else [], modelpack.numbered(model.name, lambda _: data)[0]
    for move in new:
        at = file.room(modelpack.MOVE)
        modelpack.head(file, at, move.name, len(move.nodes), 5)
        file.put("2f", at + 112, move.length, move.blend)
        file.words(at + 120, move.root, 64)
        file.put("I", at + 72, modelpack.tree_of(file, model, move.nodes, numbers, model))
        seats.append(at)
    file.many(120, "I", [(at,) for at in seats])
    file.body += modelpack.NOTES + BEGINS + f"{size} {first} {many} {room} | ".encode() + says
    file.body += bytes(4 - len(file.body) % 4)
    out = struct.pack("<3I", 0, len(file.body), len(file.raw)) + bytes(file.body) + bytes(file.raw)
    if data[:4] != out[:4] or data[8:12] != out[8:12] or added(out).original != data:
        raise ValueError(f"the file of {where} didn't come back as it was, so nothing was put into it")
    return out


def as_text(move, name):
    return "\n".join([f"newanim {move.name} {name}", f"  length {move.length:.5f}", f"  transtime {move.blend:.5f}", f"  animroot {move.root}", *(modeltext.node_text(node, True) for node in move.nodes),
                      f"doneanim {move.name} {name}"])


def named(data):
    """The names of all movements in a file, in small letters"""
    if not modelpack.is_ready(data):
        return {name.lower() for name in re.findall(r"(?mi)^\s*newanim\s+(\S+)", data.decode("latin1"))}
    first, many = struct.unpack_from("<2I", data, 12 + 120)
    return {data[12 + at + 8:12 + at + 72].split(b"\0")[0].decode("latin1").lower() for at in struct.unpack_from(f"<{many}I", data, 12 + first)} if many else set()


def shafts(learned, hands, haks, man):
    """The files for whoever has other arms than the man -> ({file: bytes}, [what to say]). learned: [teaching.Learned], hands: the bodies for which it is wished, or None: then only what such a file has from before
    is made anew, or those people would go on with the old one. haks: the one that gets it first"""
    if hands is None and not any(added(find_in(haks[:1], file)) for file in FILES):
        return {}, []
    find, out, said, idle = finder(haks), {}, [], []
    for kin in kins(find):
        data, where = terrain.found_file(kin.file, haks)
        had, new, worst = added(data), [], [0.0, 0.0]
        for one in learned:
            node, again = one.own.node, bool(had) and one.own.node in had.names
            if not again and (hands is None or not {*hands} & {*kin.people}) or not one.shaft:
                continue
            before = max(beside(body, one.move, scale * kin.size) for body, scale in kin.people.items())
            if before <= THICK and not again:
                idle.append(f"{one.own.name} by {people_of(kin)}")
                continue
            move, _ = rhythm.movement(node, arms_of(kin, man), one.acted, one.own.long, one.own.loops, one.hits)
            now = max(beside(body, move, scale * kin.size) for body, scale in kin.people.items())
            worst = [max(worst[0], before), max(worst[1], now)]
            new.append((one.own.name, resized(move, kin.size)))
        gone = {one.own.node for one in learned if had and one.own.node in had.names and not one.shaft}  # its name is another movement now, for which nobody needs it
        if not new and not gone:
            continue
        original, where, kept = (had.original, had.where, had.kept) if had else (data, where, where == f"the hak {haks[0]}")
        model = modeltext.from_binary(original) if modelpack.is_ready(original) else modeltext.from_text(original.decode("latin1"))
        ours = [written(move, model, joints(find(f"{SHARED}.mdl").decode("latin1"))) for _, move in new]
        stay = [move for move in had.moves if move.name.lower() not in gone | {one.name.lower() for one in ours}] if had else []
        try:
            out[kin.file] = joined(original, sorted([*stay, *ours], key=lambda move: move.name.lower()), where, kept) if stay or ours else original
        except (ValueError, struct.error) as problem:  # another hak has its own movement at this place, or a file of a kind that nobody knows
            said.append(f"CHECK {kin.file}: {problem}, so {people_of(kin)} keep the common movement.")
            continue
        if ours:
            said.append(f"Both hands on the shaft: {kin.file} is a copy of the one in {where}, with {', '.join(name for name, _ in new)} for the arms of {people_of(kin)} behind all that it has. All {people_of(kin)} of the "
                        f"module use this file from now on, for all that they do. The left hand is at most {max(1, round(worst[1] * 100))} cm beside the shaft there, and was {round(worst[0] * 100)}.")
    if hands is not None:
        said += [f"No file is needed for {'; '.join(idle)}: both hands are on the shaft already."] if idle else []
        said += [f"{one.own.name}: not both hands hold one thing in it, so there is nothing to do for the shaft." for one in learned if not one.shaft]
        said += ['Out again, and the hak is as it was: make_movement("take both hands on the shaft out").'] if out else []
    return out, said


def find_in(haks, file):
    """The file as one of these haks has it, or as it is shown so far, or None"""
    return hakbox.all_files(*haks, like=re.escape(file) + "$").get(file)


def taken_out(hak):
    """-> ({file: how it was} for those that the hak had before, {file: how it was} for those that go out of it), all that was put into it here"""
    back, gone = {}, {}
    for file in FILES:
        if had := added(find_in([hak], file)):
            (back if had.kept else gone)[file] = had.original
    return back, gone


def finder(haks):
    """find(file) -> its bytes, or None, as the module sees it"""
    def find(name):
        try:
            return terrain.found_file(name, haks)[0]
        except (ValueError, OSError):
            return None
    return find
