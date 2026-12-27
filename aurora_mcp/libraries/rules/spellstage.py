"""A spell while it is cast, for the previewer: somebody gathers the magic and casts, it flies, hits whoever stands there, and what stays lies on the ground. How long each part takes, which movement it is and which light
belongs to it stands in the row of the spell in spells.2da, and what happens at the target in its script, which names rows of visualeffects.2da and vfx_persistent.2da. How far the targets stand and how fast a thing flies
is ours: in the game that hangs on where somebody clicks."""
import math
import re
from typing import NamedTuple

from shelf import bench

STANDS, BEFORE, AFTER = "pause1", 0.7, 2.2  # seconds before the first word, and after the last thing has happened
LASTS = 3.2  # what stays is seen for so long, however many rounds it lies there in the game
FAST = 13.0  # meters in a second
CASTS = {"out": "castout", "self": "castself", "up": "castup", "area": "castarea", "touch": "castpoint", "attack": "castout"}
SEEN = {"view": [16, 10, 0.84], "light": {"night": {"around": "#626e9a", "sun": "#a9b6dd", "from": [0.2, 1, 0.9]}}}  # from the side, in the light of a full moon: a spell shines in the dark, and who casts it is still seen
AWAY = {"P": 0, "T": 1.5, "S": 4.4, "M": 5.0, "L": 5.6}  # column Range -> how far the target stands
EAST, WEST = 270, 90  # a creature looks north, and turns counterclockwise
CASTERS = (  # column of spells.2da -> who casts it, as somebody would ask for them
    ("WIZ_SORC", "an old wizard called Caster with a long white beard in a blue robe, unarmed"), ("CLERIC", "a human cleric called Caster in a white and gold robe, blond, unarmed"),
    ("DRUID", "an elven druid woman called Caster in green leather, red hair, unarmed"), ("PALADIN", "a human paladin called Caster in shining full plate, unarmed"),
    ("RANGER", "an elven ranger called Caster in green leather, brown hair, unarmed"), ("BARD", "a bard woman called Caster in a purple dress, black hair, unarmed"))
FRIEND, GOBLIN = "a town guard called Friend in chainmail and blue, unarmed", {"Appearance_Type": 86}
PLACES = {"IMP_IMPACT_NODE": "Impact", "IMP_HEADCON_NODE": "headconjure"}  # column of visualeffects.2da -> the node of whoever it is on. All others lie at their feet


class Light(NamedTuple):
    model: str
    place: str = ""  # "Impact", "headconjure", or "": at the feet
    kind: str = "hit"  # hit: on each target, burst: once, where the spell comes down, stays: on them for a while, field: on the ground, beam


def lights(on, scripts):
    """What a script of our own shows at its target -> [Light]. It names the rows by their numbers"""
    out = []
    for text in scripts:
        for what, n in re.findall(r"Effect(VisualEffect|AreaOfEffect|Beam)\(\s*(\d+)", text):
            if what == "AreaOfEffect":
                cells = on.row("vfx_persistent", int(n))
                out += [Light(str(cells["MODEL01"]).lower(), kind="field")] * bool(cells.get("MODEL01"))
                continue
            cells = on.row("visualeffects", int(n))
            label = str(cells.get("LABEL") or "")
            if what == "Beam":
                name = on.row("progfx", int(cells.get("PROGFX_DURATION") or -1)).get("PARAM1")
                out += [Light(str(name).lower(), "Impact", "beam")] * bool(name)
            elif "CESSATE" not in label and (hit := next(((column, name) for column, name in cells.items() if name and re.fullmatch(r"IMP_\w+_NODE", column)), None)):
                out.append(Light(str(hit[1]).lower(), PLACES.get(hit[0], ""), "stays" if cells.get("TYPE_FD") == "D" else "burst" if "FNF" in label else "hit"))
    return [one for one in dict.fromkeys(out) if on.pictures.find(f"{one.model}.mdl")]


def somebody(who, moves):
    """[thing] of a person from a sentence, who can do this"""
    return bench.seen_people(who, "", "my_things", [STANDS, *moves])[0][0].thing


def played(on, cells, scripts=()):
    """The parts of the scene -> ([thing], how long a round takes, when one sees most of it, its box), or None if it can't be played, for a scene of its lights side by side. cells: its row in spells.2da, with names in capital letters"""
    if not (cells.get("CONJANIM") and cells.get("CASTANIM")):
        return None
    harms, shown = cells.get("HOSTILESETTING") == "1", lights(on, scripts)
    seconds = lambda column, usual: min(4.0, int(cells.get(column) or usual) / 1000)
    gathers, casts = ("conjure2" if cells["CONJANIM"] == "head" else "conjure1"), CASTS.get(cells["CASTANIM"], "castout")
    begins, ends = BEFORE, BEFORE + seconds("CONJTIME", 1500)
    leaves, over = ends + 0.4, ends + seconds("CASTTIME", 1000)
    cone, own = bool(cells.get("CASTHANDVISUAL")) and not cells.get("PROJMODEL"), cells.get("RANGE") == "P" or cells["CASTANIM"] == "self"
    wide = min(5.0, float(cells.get("TARGETSIZEX") or 0)) if cells.get("TARGETSHAPE") == "sphere" else 0
    away = 0 if own else 3.6 if cone else AWAY.get(str(cells.get("RANGE")), 6.0)
    flies = bool(cells.get("PROJMODEL")) and not own
    lands = leaves + (away / FAST if flies else 0.35 if cone else 0.1)
    fields = [one for one in shown if one.kind == "field"]
    stays = LASTS if any(one.kind in ("field", "stays") for one in shown) else 0
    long = lands + max(stays, 1.4) + AFTER
    here, there = -away / 2, away / 2

    caster = somebody(next((who for column, who in CASTERS if cells.get(column)), CASTERS[0][1]), [gathers, casts])
    things = [caster | {"at": [here, 0, 0], "turn": EAST, "acts": [[0, STANDS], [begins, gathers], [ends, casts], [over, STANDS]]}]
    if not own:
        spots = [(there, 0)] + ([(there + 0.5, 1.25), (there + 0.8, -1.2)] if harms and (wide or cone) else [])
        falls = harms and len(re.findall(r"EffectDamage\(", "\n".join(scripts))) > 0
        for x, y in spots:
            who = on.creature(GOBLIN, moves=[STANDS, "damages", "kdbckdie", "deadbck"]).thing if harms else somebody(FRIEND, ["victoryfr"])
            late = lands + 0.12 * math.hypot(x - there, y)
            acts = [[0, STANDS], *([[late, "kdbckdie"], [late + 1.3, "deadbck"]] if falls else [[late, "damages"], [late + 0.5, STANDS]] if harms else [[lands + 0.9, "victoryfr"], [lands + 3.0, STANDS]])]
            things.append(who | {"at": [x, y, 0], "turn": WEST, "acts": acts})
    goals = range(1, len(things)) if not own else [0]

    def light(name, moment, seen, **more):
        if name and on.pictures.find(f"{str(name).lower()}.mdl"):
            things.append(on.effect(str(name).lower(), moment).thing | {"seen": [round(t, 2) for t in seen], "turn": EAST} | more)
    for column, place in (("CONJHANDVISUAL", "handconjure"), ("CONJHEADVISUAL", "headconjure"), ("CONJGRNDVISUAL", "")):
        light(cells.get(column), "cast", [begins, ends + 0.2], **({"on": [0, place]} if place else {"at": [here, 0, 0]}))
    for column, place in (("CASTHANDVISUAL", "handconjure"), ("CASTHEADVISUAL", "headconjure"), ("CASTGRNDVISUAL", "")):
        light(cells.get(column), "cast", [ends + 0.25, over + 0.2], **({"on": [0, place]} if place else {"at": [here, 0, 0]}))
    if flies:
        light(cells["PROJMODEL"], "flies", [leaves, lands], flies=[[0, "handconjure"], [there, 0, 0 if wide else 1.0]])
    for one in shown:
        if one.kind == "field":
            many = max(1, min(9, round((wide or 3.3) ** 2)))
            for n in range(many):  # in the game they lie about in the circle, too
                far, way = (wide or 3.3) * 0.75 * math.sqrt(n / many), n * 2.4
                light(one.model, "stays", [lands + 0.3, lands + LASTS], at=[round(there + far * math.cos(way), 2), round(far * math.sin(way), 2), 0])
        elif one.kind == "burst":
            light(one.model, "lands", [lands, long - 0.3], at=[there, 0, 0])
        elif one.kind == "beam":
            light(one.model, "flies", [leaves, over + 0.6], on=[0, "handconjure"], to=[1, "Impact"])
        else:
            for n in goals:
                light(one.model, one.kind, [lands, lands + LASTS if one.kind == "stays" else long - 0.3], **({"on": [n, one.place]} if one.place else {"at": things[n]["at"]}))
    side, falling = max(wide, 1.3), 1.0 if harms and not own else 0  # whoever falls lies behind the place where they stood
    return things, round(long, 2), round(lands + 0.4, 2), [[here - 0.9, -side, 0], [there + max(0.9, wide) + falling, side, 2.3]]
