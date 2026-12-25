"""How a spell looks and sounds, in its four moments: while it is cast, on its way, where it lands, and what stays. The game has a family of effects for eleven powers (fire, cold, holy ...).
If one fits it is taken as it is. If another color is wanted, or the game has none for this power, its model is copied in the new color: every flame, spark, lamp and picture of it.
Library "spells"."""
import functools
import math
import re
import zlib
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageStat

import colors
import hakbox
import modelbox
import modeltext
from tilemix import read_picture


class Power(NamedTuple):
    words: str
    ending: str  # of its effects in the game: vco_mehanFIRE01
    color: str  # as light, for effects the game doesn't have
    hits: tuple  # rows of visualeffects.2da on somebody: small, larger
    burst: int | None  # and around a spot
    beam: int
    cone: str  # shown at the hand; None: another one in the color
    field: int | None  # row of vfx_persistent.2da for what stays on the ground


POWERS = {
    "fire": Power(r"fire|fiery|flam(?:e|es|ing)|burn\w*|blaz\w*|inferno|infernal|lava|magma|embers?|scorch\w*|ignit\w*", "fire", "ff7010", (61, 60), 22, 210, "var_conefire", 1),
    "cold": Power(r"cold|ic[ey]|icicles?|frost\w*|freez\w*|frozen|snow\w*|winter\w*|glacial|chill\w*|hail|blizzard", "cold", "50b0ff", (63, 62), None, 211, "var_conecold", None),
    "electricity": Power(r"electric\w*|lightning|shock\w*|storm\w*|spark\w*|static|jolt\w*", "elec", "7090ff", (75, 74), 459, 73, "var_conespar", None),
    "acid": Power(r"acid\w*|corrosi\w*|caustic|slim[ey]|ooz\w*|dissol\w*", "acid", "70ff20", (44, 44), 257, 447, "vca_coneacid01", 0),
    "sonic": Power(r"sonic|sound|thunder\w*|scream\w*|shriek\w*|roar\w*|boom\w*|loud|echo\w*|shout\w*|howl\w*", "sonc", "a0a0ff", (96, 96), 183, 215, "vca_conesonc01", None),
    "divine": Power(r"holy|divine|bless\w*|radian\w*|sacred|celestial|heavenly|angel\w*|sun\w*|godly|smit\w*", "holy", "ffe890", (98, 55), 189, 212, None, None),
    "negative": Power(r"negative|necro\w*|shadow\w*|dark\w*|death\w*|deadly|unholy|evil|wither\w*|vampir\w*|demon\w*|blood\w*|curs\w*|soul\w*|grave|undead|hell\w*|bone\w*|wicked|doom\w*", "evil", "c01030", (81, 217), 258, 214,
                      "vca_coneevil01", 3),
    "mind": Power(r"mind\w*|psychic|psionic|mental|charm\w*|dream\w*|sleep\w*|confus\w*|illusion\w*|hypno\w*|fear|terror|nightmare\w*|madness", "mind", "d060ff", (202, 202), 262, 213, None, 4),
    "nature": Power(r"natur\w*|plants?|vines?|thorn\w*|lea(?:f|ves)|earth\w*|stone|rock\w*|poison\w*|venom\w*|toxic|insects?|druid\w*|wind\w*|sand\w*|roots?|spores?|moss\w*|beast\w*", "natr", "60c030", (84, 84), 259, 447, "vca_conenatr01", 2),
    "positive": Power(r"heal\w*|cur(?:e|es|ing)|positive|life|restor\w*|vital\w*|mend\w*", "heal", "80c0ff", (68, 67), 188, 212, None, None),
    "magic": Power(r"magic\w*|arcane|force|mystic\w*|energy|spell\w*|moon\w*|star\w*|cosmic|astral|void", "odd", "a060ff", (76, 76), None, 215, None, None),
}
SMOKE = r"smok\w*|mists?|misty|fogs?|foggy|clouds?|gas(?:es)?|vapou?rs?|steam\w*|haz[ey]|dust\w*"
AURAS = {548: "ff0000", 549: "00c000", 550: "0000ff", 551: "ff00ff", 552: "ffff00", 553: "ffffff", 554: "ff8000", 555: "804000", 556: "8000ff", 557: "00ffff"}  # a shine on the whole body
FALLBACK = {"burst": 22, "field": 2, "cone": "var_conecold"}  # these take a new color well
SAME = 0.09  # two colors that are closer than that count as one


def light(words):
    """The color in words as light -> (r, g, b), or None. Nothing shines black: that becomes a very dark violet"""
    lab = colors.meant(words)
    if lab is None:
        return None
    if math.hypot(*lab[1:]) < 0.03 and lab[0] >= 0.3:
        return (255, 255, 255) if lab[0] > 0.75 else (190, 190, 200)
    if lab[0] < 0.3 and math.hypot(*lab[1:]) < 0.04:
        return 70, 20, 110
    best = min(((r, g, b) for r in range(0, 256, 17) for g in range(0, 256, 17) for b in range(0, 256, 17)), key=lambda c: math.dist(lab, _lab(c)))
    return full(best)


@functools.cache
def _lab(rgb):
    return colors.lab(bytes(rgb))


def full(color):
    """As bright as it can be, and clearer than cloth of that color"""
    low, high = min(color), max(1, *color)
    pure = min(0.8, max(0.0, 1.6 * ((high - low) / high - 0.12)))
    color = [c - pure * low for c in color]
    return tuple(round(255 * c / max(1, *color)) for c in color)


def alike(one, other):
    return math.dist(_lab(tuple(one))[1:], _lab(tuple(other))[1:]) < SAME


def in_36(data, long=6):
    number, out = zlib.crc32(data.encode()), ""
    while number:
        number, digit = divmod(number, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[digit] + out
    return out[-long:].rjust(long, "0")


class Effects:
    """Effects of the game, and those that are made on the way. tables: name -> hakbox.Table, the same one each time. find: file -> its bytes or None"""
    def __init__(self, tables, find):
        self.tables, self.find, self.files, self.changed, self.shown, self.made = tables, find, {}, set(), [], {}

    # ---- pictures and models in another color -------------------------------------------------------------------------
    @functools.cached_property
    def pictures(self):
        return {}

    def picture(self, name):
        """(picture, how colorful it is from 0 to 1) or None"""
        name = name.lower()
        if name not in self.pictures:
            data, ending = next(((data, ending) for ending in ("dds", "tga") if (data := self.find(f"{name}.{ending}"))), (None, ""))
            try:
                picture = read_picture(data, f"{name}.{ending}") if data else None
            except (OSError, ValueError):
                picture = None
            much = 0.0
            if picture:
                small = picture.convert("RGB").resize((32, 32))
                sums = [sum(v) for v in zip(*((max(p) - min(p), max(p)) for p in small.get_flattened_data()))]
                much = sums[0] / max(1, sums[1])
            self.pictures[name] = picture and (picture, much)
        return self.pictures[name]

    def gray(self, name, color=None):
        """The name of a copy of this picture without its color, or in another one"""
        code = f"{'fxt' + short(color) if color else 'fxg'}_{in_36(name.lower())}"
        if f"{code}.tga" not in self.files:
            whole = self.picture(name)[0]
            *rgb, clear = whole.split()
            top = functools.reduce(ImageChops.lighter, rgb)
            out = [top.point(lambda v, c=c: round(v * (0.25 * v / 255 + (1 - 0.25 * v / 255) * c / 255))) for c in color] if color else [top] * 3
            self.files[f"{code}.tga"] = modelbox.tga(Image.merge("RGBA", (*out, clear)) if clear.getextrema()[0] < 255 else Image.merge("RGB", out))
            if more := self.find(f"{name.lower()}.txi"):
                self.files[f"{code}.txi"] = more
        return code

    def color_of(self, name):
        """The color one sees on a model of an effect, or None"""
        if not (data := self.find(f"{name}.mdl")):
            return None
        total, sums = 0.0, [0.0, 0.0, 0.0]
        for node in modeltext.read(data).nodes:
            word = {"emitter": "colorstart", "light": "color"}.get(node.kind)
            picture = self.picture(str((node.values.get("texture") or ["null"])[0])) if node.kind == "emitter" else None
            for rgb in ([node.numbers(word), node.numbers("colorend")] if word else []) + ([[v / 255 for v in ImageStat.Stat(picture[0].convert("RGB")).mean]] if picture and picture[1] > 0.3 else []):
                if len(rgb) == 3 and (much := max(rgb) - min(rgb)) > 0.1:
                    total, sums = total + much, [a + much * b / max(rgb) for a, b in zip(sums, rgb)]
        return full([round(255 * v / total) for v in sums]) if total else (255, 255, 255)

    def model(self, name, color=None, smoke=False):
        """The name of this model in a color: itself, if it looks like that already. smoke: what is gray on it gets the color, too"""
        name = name.lower()
        if color is None or not (data := self.find(f"{name}.mdl")) or not smoke and alike(self.color_of(name), color):
            return name
        code = f"fx{short(color)}{'s' if smoke else ''}_{in_36(name)}"
        if f"{code}.mdl" in self.files:
            return code
        self.files[f"{code}.mdl"] = b""  # a model that names itself
        self.made[code] = name
        model = modeltext.read(data)
        old, model.name = model.name, code
        for nodes in (model.nodes, *(move.nodes for move in model.moves)):
            for node in nodes:
                node.name = code if node.name.lower() == old.lower() else node.name
                node.parent = code if (node.parent or "").lower() == old.lower() else node.parent
        for move in model.moves:
            move.root = code if move.root.lower() == old.lower() else move.root
        kinds, tone = {node.name.lower(): node for node in model.nodes}, [c / 255 for c in color]
        plain, painted, foggy = {}, set(), set()  # smoke in a color has to be bright enough to show it; those that have their color from the picture shall have none of their white from here
        for node in model.nodes:
            if node.kind == "emitter":
                texture = str((node.values.get("texture") or ["null"])[0]).lower()
                picture = self.picture(texture) if texture != "null" else None
                bright = picture and picture[1] > 0.2
                if bright:
                    painted.add(node.name.lower())
                    node.values["texture"] = [self.gray(texture)]
                gray = "smoke" in texture and str((node.values.get("blend") or [""])[0]).lower() == "normal" and max(max(v) - min(v) for v in (node.numbers("colorstart", (1, 1, 1)), node.numbers("colorend", (1, 1, 1)))) < 0.1
                plain[node.name.lower()] = texture == "null" or gray and not smoke
                if smoke and "smoke" in texture and str((node.values.get("blend") or [""])[0]).lower() == "normal":
                    foggy.add(node.name.lower())
            elif node.tables.get("faces") and self.picture(texture := str((node.values.get("bitmap") or ["null"])[0]).lower()):
                node.values["bitmap"] = [self.gray(texture, color)]
                if max(lit := node.numbers("selfillumcolor", (0, 0, 0))) > 0:
                    node.values["selfillumcolor"] = [max(lit) * c for c in tone]
            elif node.kind == "reference" and (other := str((node.values.get("refmodel") or [""])[0]).lower()) and self.find(f"{other}.mdl"):
                node.values["refmodel"] = [self.model(other, color, smoke)]
        for nodes in (model.nodes, *(move.nodes for move in model.moves)):
            for node in nodes:
                of = kinds.get(node.name.lower(), node)
                if of.kind == "light":
                    dye(node, ("color",), lambda rgb: [max(rgb) * c for c in tone])
                elif of.kind == "emitter" and not plain.get(of.name.lower()):
                    dye(node, ("colorstart", "colorend"), lambda rgb: tinted([max(c, 0.6) for c in rgb] if of.name.lower() in foggy else rgb, tone, 0.08 if of.name.lower() in painted else 0.3))
        self.files[f"{code}.mdl"] = modeltext.write(model)
        return code

    # ---- rows ------------------------------------------------------------------------------------------------------------
    def put(self, table, label, cells):
        """The number of a row with this label. One that is there is used again"""
        rows = self.tables(table)
        at = rows.column("Label")
        if (n := next((n for n, row in enumerate(rows.rows) if str(row[at] or "").lower() == label.lower()), None)) is None:
            n = hakbox.new_row(rows)
        new = [cells.get(column) for column in rows.columns]
        new[at] = label
        if rows.rows[n] != new:
            rows.rows[n] = new
            self.changed.add(f"{table}.2da")
        return n

    def cells(self, table, n):
        rows = self.tables(table)
        return dict(zip(rows.columns, rows.rows[n]))

    def effect(self, n, color=None, smoke=False, moment="lands", sound=None):
        """The row of visualeffects.2da that looks like row n in this color"""
        cells = self.cells("visualeffects", n)
        nodes = [c for c in cells if re.fullmatch(r"(Imp|Ces)_\w+_Node", c) and cells[c]]
        new = {c: self.model(cells[c], color, smoke) for c in nodes}
        self.shown += [(moment, name) for name in dict.fromkeys(new.values())][:1]
        if sound and sound.lower() != str(cells.get("SoundImpact") or "").lower():
            new["SoundImpact"] = sound
        if all(str(cells[c] or "").lower() == str(v).lower() for c, v in new.items()):
            return n
        return self.put("visualeffects", f"OWN_{(cells['Label'] or str(n)).removeprefix('VFX_')}_{short(color) if color else ''}{'S' if smoke else ''}{'_' + sound.upper() if sound else ''}", cells | new)

    def beam(self, n, color=None):
        """The same for a ray from the hand: its model stands in progfx.2da"""
        cells = self.cells("visualeffects", n)
        way = self.cells("progfx", int(cells["ProgFX_Duration"]))
        name = self.model(way["Param1"], color)
        self.shown.append(("flies", name))
        if name == way["Param1"].lower():
            return n
        row = self.put("progfx", f"OwnBeam_{short(color)}_{n}", way | {"Param1": name})
        return self.put("visualeffects", f"OWN_{cells['Label'].removeprefix('VFX_')}_{short(color)}", cells | {"ProgFX_Duration": str(row)})

    def field(self, n, color=None, radius=5.0):
        """The row of vfx_persistent.2da for what stays on the ground. Its scripts are named by the script of the spell"""
        cells = self.cells("vfx_persistent", n)
        new = {c: self.model(cells[c], color, smoke=True) for c in cells if re.fullmatch(r"MODEL(?:MIN)?0\d", c) and cells[c]}
        self.shown.append(("stays", new.get("MODEL01", "")))
        if abs(radius - float(cells["RADIUS"] or 0)) < 0.01 and all(v == str(cells[c]).lower() for c, v in new.items()):
            return n
        wide = (radius / float(cells["RADIUS"] or 5)) ** 2
        many = {c: str(max(1, min(30, round(int(cells[c]) * wide)))) for c in ("NUMACT01", "NUMACT02", "NUMACT03") if cells.get(c)}
        return self.put("vfx_persistent", f"OWN_{(cells['LABEL'] or '').removeprefix('VFX_')}_{short(color) if color else ''}_{radius:g}".replace(".", "_"),
                        cells | new | many | {"RADIUS": f"{radius:g}", "ONENTER": None, "ONEXIT": None, "HEARTBEAT": None})

    def written(self):
        """{file: bytes} for the hak"""
        return self.files | {name: self.tables(name[:-4]).data() for name in sorted(self.changed)}


def dye(node, words, how):
    """Changes these colors of a node, also where they change with time"""
    for word in words:
        if word in node.values:
            node.values[word] = [round(v, 4) for v in how(node.numbers(word))]
        for key in (f"{word}key", f"{word}bezierkey"):
            if key in node.tables:
                node.tables[key] = [[row[0], *(round(v, 4) for v in how([float(v) for v in row[1:4]])), *row[4:]] for row in node.tables[key]]


def tinted(rgb, tone, pale=0.3):
    """A color of a flame in a new tone: as bright as before, and what was white stays a little lighter than the rest"""
    high = max(rgb)
    if high <= 0:
        return list(rgb)
    white = pale * min(rgb) / high
    return [high * (white + (1 - white) * c) for c in tone]


def short(color):
    return "".join(f"{round(c / 17):x}" for c in color)


# ---- the four moments ------------------------------------------------------------------------------------------------
def chant(school, high, woman):
    school = {"C": "conj", "E": "ench", "I": "illu", "N": "necr", "V": "evoc", "D": "ench", "A": "ench", "T": "ench"}[school]  # the last three have no voice of their own in the game
    return f"vs_chant_{school}_{'h' if high else 'l'}{'f' if woman else 'm'}"


def casting(fx, power, color, level, school, way, voice=""):
    """The columns of spells.2da for the casting and the way to the target. way: ball, bolt, beam, cone, self, touch, rain, field, summon, wave"""
    of = POWERS[power].ending
    place = "Grnd" if way in ("field", "summon") or way == "self" and level > 2 else "Head" if way in ("rain", "wave") else "Hand"
    names = {"Grnd": [f"vco_megrd{of}01", f"vco_lgrin{of}01"] if level < 5 else [f"vco_lgrin{of}01", f"vco_megrd{of}01"], "Head": [f"vco_mehed{of}01"],
             "Hand": [f"vco_smhan{of}01"] if level < 2 else [f"vco_mehan{of}0{min(3, 1 + level // 3)}"] if level < 7 else [f"vco_mebal{of}01"]}[place]
    name = next((n for n in names if fx.find(f"{n}.mdl")), "")
    sounds = [name.replace("vco_", "sco_"), *(f"sco_{size}{of}0{n}" for size in ("mehan", "megrd", "lgrin", "mehed", "mebal") for n in (1, 2, 3)), "sco_mehanodd01"]
    cells = {"ConjTime": "1500", "ConjAnim": "head" if place == "Head" else "hand", "ConjHeadVisual": None, "ConjHandVisual": None, "ConjGrndVisual": None,
             "ConjSoundVFX": next((s for s in sounds if fx.find(f"{s}.wav")), None), "ConjSoundMale": chant(school, level > 4, False), "ConjSoundFemale": chant(school, level > 4, True),
             "CastAnim": {"ball": "area", "bolt": "out", "beam": "out", "cone": "out", "self": "self", "touch": "touch", "rain": "up", "wave": "up", "field": "area", "summon": "out"}[way],
             "CastTime": "1700" if way in ("cone", "beam") else "1000", "CastHeadVisual": None, "CastHandVisual": None, "CastGrndVisual": None, "CastSound": None,
             "Proj": "0", "ProjModel": None, "ProjType": None, "ProjSpwnPoint": None, "ProjSound": None, "ProjOrientation": None, "HasProjectile": "0"}
    if name:
        cells[f"Conj{place}Visual"] = fx.model(name, color)
        fx.shown.append(("cast", cells[f"Conj{place}Visual"]))
    if way == "cone":
        cone = POWERS[power].cone or FALLBACK["cone"]
        tone = color or (None if POWERS[power].cone else light("#" + POWERS[power].color))
        cells["CastHandVisual"] = fx.model(cone, tone)
        cells["CastSound"] = next((s for s in (cone.replace("var_", "sar_"), cone.replace("vca_", "sca_"), "sar_conespar") if fx.find(f"{s}.wav")), None)
        fx.shown.append(("flies", cells["CastHandVisual"]))
    if way in ("ball", "bolt"):
        model, tone = ("vpr_fireball" if way == "ball" else f"vpr_ecto{of}01"), color
        if way == "ball" and power != "fire":
            tone = color or light("#" + POWERS[power].color)
        if not fx.find(f"{model}.mdl"):
            model = "vpr_los"
        cells |= {"Proj": "1", "ProjModel": fx.model(model, tone), "ProjType": "homing", "ProjSpwnPoint": "hand", "ProjOrientation": "path", "HasProjectile": "1",
                  "ProjSound": next((s for s in (("spr_fireball",) if way == "ball" else ()) + (f"spr_ecto{of}01", "spr_los") if fx.find(f"{s}.wav")), None)}
        fx.shown.append(("flies", cells["ProjModel"]))
    if voice:
        cells["CastSound"] = voice
    return cells


def aura(color):
    """The row for a shine of that color on the whole body"""
    return min(AURAS, key=lambda n: math.dist(_lab(tuple(color)), _lab(tuple(bytes.fromhex(AURAS[n])))))


# ---- icons -------------------------------------------------------------------------------------------------------------
def star(d, x, y, long, wide, rays, turn=0.0):
    spots = []
    for n in range(rays * 2):
        r, a = (long, wide)[n % 2], math.pi * n / rays + turn
        spots.append((x + r * math.sin(a), y - r * math.cos(a)))
    d.polygon(spots, 255)


def _ball(d):
    for n, (x, y, w) in enumerate(((20, 60, 9), (60, 18, 9), (30, 30, 14), (8, 26, 6))):
        d.polygon([(x, y), (150 + 14 * n, 120), (120, 150 + 10 * n)], 150)
    d.ellipse((96, 96, 226, 226), 255)


def _flame(d):
    d.polygon([(128, 14), (178, 92), (206, 78), (212, 160), (182, 226), (128, 244), (74, 226), (44, 160), (58, 96), (92, 116)], 220)
    d.polygon([(130, 120), (164, 178), (150, 224), (128, 232), (104, 222), (92, 180)], 0)


def _bolt(d):
    d.polygon([(150, 8), (62, 140), (120, 140), (84, 248), (200, 100), (138, 100), (186, 8)], 255)


def _flake(d):
    for n in range(6):
        a = math.pi * n / 3
        at = lambda r, b=0.0: (128 + r * math.sin(a + b), 128 - r * math.cos(a + b))
        d.line((128, 128, *at(112)), 255, 13)
        for b in (-0.33, 0.33):
            d.line((*at(62), *at(98, b)), 230, 10)


def _drop(d):
    d.polygon([(128, 10), (196, 130), (60, 130)], 245)
    d.ellipse((50, 96, 206, 246), 245)


def _rings(d):
    for r, v in ((112, 130), (80, 185), (46, 235)):
        d.ellipse((128 - r, 128 - r, 128 + r, 128 + r), None, v, 14)
    d.ellipse((108, 108, 148, 148), 255)


def _sun(d):
    star(d, 128, 128, 122, 34, 8)
    d.ellipse((78, 78, 178, 178), 255)


def _cross(d):
    star(d, 128, 128, 122, 16, 4)
    d.rectangle((108, 52, 148, 204), 255)
    d.rectangle((52, 108, 204, 148), 255)


def _skull(d):
    d.ellipse((48, 22, 208, 186), 235)
    d.rectangle((86, 160, 170, 232), 235)
    for x in (78, 142):
        d.ellipse((x, 88, x + 40, 138), 0)
    d.polygon([(128, 138), (142, 168), (114, 168)], 0)
    for x in (104, 126, 148):
        d.line((x, 196, x, 234), 0, 6)


def _spiral(d):
    last = None
    for n in range(150):
        a, r = n * 0.125, 6 + n * 0.72
        spot = (128 + r * math.cos(a), 128 + r * math.sin(a))
        if last:
            d.line((*last, *spot), 160 + n // 2, 14)
        last = spot


def _shield(d):
    d.polygon([(128, 16), (214, 46), (206, 150), (128, 242), (50, 150), (42, 46)], 235)
    d.polygon([(128, 46), (184, 66), (178, 142), (128, 204), (78, 142), (72, 66)], 70)
    star(d, 128, 116, 58, 16, 4)


def _eye(d):
    d.polygon([(8, 128), (70, 72), (128, 56), (186, 72), (248, 128), (186, 184), (128, 200), (70, 184)], 235)
    d.ellipse((78, 78, 178, 178), 0)
    d.ellipse((104, 104, 152, 152), 255)


def _cloud(d):
    for x, y, r, v in ((84, 150, 56, 190), (172, 154, 52, 180), (128, 104, 62, 230), (60, 196, 34, 140), (196, 200, 32, 140), (126, 196, 44, 170)):
        d.ellipse((x - r, y - r, x + r, y + r), v)


def _leaf(d):
    d.polygon([(40, 222), (52, 110), (120, 40), (226, 22), (214, 130), (146, 200)], 230)
    d.line((30, 236, 190, 58), 0, 9)


def _up(d):
    for y in (20, 92, 164):
        d.polygon([(128, y), (214, y + 74), (170, y + 74), (128, y + 40), (86, y + 74), (42, y + 74)], 255 - y // 2)


def _down(d):
    for y in (236, 164, 92):
        d.polygon([(128, y), (214, y - 74), (170, y - 74), (128, y - 40), (86, y - 74), (42, y - 74)], 110 + y // 2)


def _paw(d):
    d.ellipse((74, 124, 182, 226), 240)
    for x, y in ((46, 86), (92, 44), (164, 44), (210, 86)):
        d.ellipse((x - 25, y - 32, x + 25, y + 32), 230)


def _chain(d):
    for x, y in ((34, 34), (96, 96), (158, 158)):
        d.ellipse((x, y, x + 68, y + 68), None, 240, 18)


def _sword(d):
    d.polygon([(214, 14), (242, 42), (112, 176), (80, 144)], 245)
    d.line((62, 126, 130, 194), 220, 22)
    d.line((92, 164, 34, 222), 200, 24)


SIGNS = {name[1:]: draw for name, draw in list(globals().items()) if name in ("_ball", "_flame", "_bolt", "_flake", "_drop", "_rings", "_sun", "_cross", "_skull", "_spiral", "_shield", "_eye", "_cloud", "_leaf",
                                                                               "_up", "_down", "_paw", "_chain", "_sword")}


def icon(sign, color, scroll=False, size=32):
    """A sign that shines in a color, on black as the game's icons are, or burnt into the parchment of a scroll"""
    mask = Image.new("L", (256, 256))
    SIGNS[sign](ImageDraw.Draw(mask))
    mask = mask.resize((200, 200), Image.Resampling.LANCZOS)
    whole = Image.new("L", (256, 256))
    whole.paste(mask, (28, 28))
    glow, rgb = whole.filter(ImageFilter.GaussianBlur(20)), tuple(max(40, c) for c in color)
    shine = ImageChops.lighter(glow.point(lambda v: int(v * 0.7)), whole.filter(ImageFilter.GaussianBlur(2)))
    soft = whole.filter(ImageFilter.GaussianBlur(14))
    drawn = Image.composite(ImageOps.colorize(shine, (0, 0, 0), tuple(c // 3 + 170 for c in rgb), rgb, midpoint=150), ImageOps.colorize(shine, (0, 0, 0), rgb), soft.point(lambda v: min(255, v * 2)))
    edge = Image.new("L", (256, 256))
    ImageDraw.Draw(edge).rounded_rectangle((4, 4, 251, 251), 30, 255)
    if scroll:
        paper = Image.effect_noise((64, 64), 60).resize((256, 256), Image.Resampling.BICUBIC)
        paper = ImageOps.colorize(paper, (120, 60, 14), (214, 140, 60))
        drawn = Image.composite(Image.composite(Image.new("RGB", (256, 256), tuple(c // 4 + 190 for c in rgb)), drawn, whole), paper, shine.point(lambda v: min(255, int(v * 1.5))))
        drawn.putalpha(edge.filter(ImageFilter.GaussianBlur(3)))
        return drawn.resize((size, size), Image.Resampling.LANCZOS)
    return Image.composite(drawn, Image.new("RGB", (256, 256)), edge).resize((size, size), Image.Resampling.LANCZOS)
