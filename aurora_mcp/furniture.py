"""What furniture is: how large, which side its back is on, how high one sits on it or puts things on it, all read from the models, so it is right for custom ones, too.
And which pieces suit a king, a poor hut or a dwarven hall."""
import collections
import functools
import re
from typing import NamedTuple

import space
import tilebook
import tilesense
import walk
from module_check import load_gff
from scenes import adjusted
from terrain import found_file, while_same

# Nearly everything looks to the south as it is, with its back to the north. These look another way: degrees they have to be turned for that
BACK = {"x0_chair2": 180, "x0_bigchair": 180, "tm_pl_bench1": 180, **{f"tm_pl_trophy{beast}": 180 for beast in ("bear", "deer", "boar", "ox", "wolf", "jagr")}, **{f"plc_flag{n}": 90 for n in range(1, 9)}}
# meters between the back and the wall, as the makers of the game left them. Less than nothing: it reaches into the wall
GAPS = {"plc_armoire": 0.18, "plc_desk": 0.17, "plc_chstdrwrs": 0.16, "plc_bed": 0.2, "plc_keg": 0.35, "x0_hangshield": -0.08, "x0_painting": 0, "x0_painting2": 0, "dd_pl_paint1": 0,
        **{f"x3_plc_wind0{n:02}": -0.45 for n in (3, 7, 10, 14, 17)}, "tm_pl_fireplace1": -0.5, "tm_pl_fireplace2": -0.5}
FLAT = 0.09  # what is lower is a rug: things stand on it


class Piece(NamedTuple):
    """One kind of furniture as it stands when it looks to the south"""
    code: str
    box: tuple  # (x1, y1, z1, x2, y2, z2) in meters around its spot
    tops: tuple  # ((height, (x1, y1, x2, y2)), ...): where something can stand on it, the largest first
    turn: int = 0  # the Bearing it needs for that
    scale: float = 1.0

    @property
    def wide(self):
        return self.box[3] - self.box[0]

    @property
    def deep(self):
        return self.box[4] - self.box[1]

    @property
    def high(self):
        return self.box[5]

    @property
    def flat(self):
        return self.box[5] < FLAT

    @property
    def top(self):
        """The top that things are put on: (height, box), or None"""
        return next(((high, box) for high, box in self.tops if space.TOP[0] - 0.2 <= high <= 1.6), None)


def quarter(box, turns):
    """A box after quarter turns counterclockwise"""
    x1, y1, x2, y2 = box
    for _ in range(turns % 4):
        x1, y1, x2, y2 = -y2, x1, -y1, x2
    return x1, y1, x2, y2


@functools.lru_cache(maxsize=2000)
@while_same(of=tilesense.faces_of)
def shape_of(model, haks=()):
    """((x1, y1, z1, x2, y2, z2), tops) of a model, or None if nothing of it is seen"""
    spots = [spot for _, corners in tilesense.faces_of(model, haks) for spot in corners]
    if not spots:
        return None
    box = tuple(min(p[i] for p in spots) for i in range(3)) + tuple(max(p[i] for p in spots) for i in range(3))
    flat = [(high, size, where) for high, size, where, _ in space.flats(model, haks) if size > 0.05]
    return box, tuple((high, where) for high, _, where in sorted(flat, key=lambda one: -one[1])[:6])


@functools.lru_cache(maxsize=500)
@while_same(of=tilesense.faces_of)
def face_of(model, haks, half, low, high):
    """Where the front of a model is, y, on a strip around its middle, half as wide as that, from low to high, if it is flat there and closed: a chimney has room for a picture. Else None"""
    faces, depths = [corners for _, corners in tilesense.faces_of(model, haks)], []
    for x in (-half, -half / 2, 0.001, half / 2, half):
        for z in (low, (low + high) / 2, high):
            hits = []
            for a, b, c in faces:
                flat = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
                if abs(flat) > 1e-9:
                    s = ((x - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (z - a[2])) / flat
                    t = ((b[0] - a[0]) * (z - a[2]) - (x - a[0]) * (b[2] - a[2])) / flat
                    if s >= -1e-6 and t >= -1e-6 and s + t <= 1 + 1e-6:
                        hits.append(a[1] + s * (b[1] - a[1]) + t * (c[1] - a[1]))
            if not hits:
                return None
            depths.append(min(hits))
    return min(depths) if max(depths) - min(depths) < 0.3 else None  # a chimney leans back a little


tilebook.forget += [shape_of, face_of]


UNSEEN = (-0.5, -0.5, 0.0, 0.5, 0.5, 1.0), ()  # the size of what is asked for by name and has no faces, only threads or clouds: a web, smoke


FALLEN = 50  # degrees: what leans so far has fallen over


class Store:
    """The pieces of a module and its haks. files: {name: bytes} of its own blueprints"""
    def __init__(self, haks=(), files=None):
        self.haks, self.files, self.known, self.models = tuple(haks), files or {}, {}, None

    def fields(self, code):
        file = f"{code}.utp"
        return load_gff(self.files.get(file) or found_file(file, self.haks)[0])[0]

    def __call__(self, code, scale=1.0):
        """The piece of a blueprint. scale: it is made so many times as large"""
        if (code, scale) not in self.known:
            self.known[code, scale] = self.of_model(code, walk.model_of(self.fields(code), self.haks), scale, UNSEEN)
        return self.known[code, scale]

    def of_model(self, code, model, scale, else_=None):
        found = shape_of(model, self.haks) or else_
        if not found:
            raise ValueError(f"Nothing is seen of {code}")
        (x1, y1, z1, x2, y2, z2), tops = found
        turn = BACK.get(code, 0)
        a, b, c, d = quarter((x1, y1, x2, y2), -turn // 90)
        return Piece(code, tuple(v * scale for v in (a, b, z1, c, d, z2)), tuple((high * scale, tuple(v * scale for v in quarter(where, -turn // 90))) for high, where in tops), turn, scale)

    def face(self, piece, half, low, high):
        """See face_of, in meters from the middle of a piece to its front. Only of one that needs no turning"""
        try:
            found = None if piece.turn else face_of(walk.model_of(self.fields(piece.code), self.haks), self.haks, *(round(v / piece.scale, 3) for v in (half, low, high)))
        except (ValueError, KeyError, IndexError, TypeError):  # as in standing
            return None
        return None if found is None else (piece.box[1] + piece.box[4]) / 2 - found * piece.scale

    def standing(self, entry):
        """What is placed somewhere, as it is in the file of an area -> (its piece, its role, "" if that has none), or None if nothing is seen of it"""
        from jobs import names_of  # which needs this file, too
        goes_for = next((str(one["Value"]) for one in entry.get("VarTable") or () if str(one["Name"]) == GOES_FOR), "")
        code, scale = str(entry.get("TemplateResRef") or "").lower(), adjusted(entry).get("scale", (1,))[0]
        try:
            model = walk.model_of(entry, self.haks)
            if code not in ROLE_OF:  # one of the user's own may look like one of these
                self.models = self.models or {walk.model_of(self.fields(one), self.haks): one for one in reversed(ROLE_OF)}
                code = self.models.get(model, code)
            role = goes_for or ROLE_OF.get(code) or next((ask.role for ask in asked(" ".join(names_of(entry)))), "")
            piece = self.of_model(code, model, scale)
            if max(abs(v) for v in adjusted(entry).get("tilt", (0, 0, 0))[1:]) >= FALLEN or code.startswith(("x0_broken", "tm_pl_brok", "x2_plc_bbook")):
                return piece, ""  # a chair that was knocked over or is broken: nobody sits on it
            role = role or ("stage" if walk.stage(model, tuple(self.haks)) else "")
            if not role and piece.box[5] - piece.box[2] < 0.005 and piece.box[2] >= FLAT:  # a sheet of water that hangs over the floor: chairs and people stand in it
                return None
            return piece, role  # as high as a table, and people stand on it
        except (ValueError, KeyError, IndexError, TypeError):  # a row that no table has, a model that shows nothing
            return None


# ---- what suits whom ------------------------------------------------------------------------
# The first style is looked up, then the ones after it. "*" is what everybody has
LIKE = {"royal": ("royal", "rich"), "rich": ("rich",), "plain": (), "poor": ("poor",), "dark": ("dark", "royal", "rich"), "dwarf": ("dwarf",), "elf": ("elf", "rich"), "drow": ("drow", "dark", "royal", "rich"),
        "wild": ("wild", "poor"), "holy": ("holy", "royal", "rich")}
STYLES = (("drow", r"drow|lolth|spider queen"), ("dark", r"evil|dark lord|vampire|necro\w*|demon\w*|devil\w*|infernal|cursed|sinister|undead|cult\w*|unholy|bane|blood"),
          ("dwarf", r"dwar\w+|duergar|gnom\w+"), ("elf", r"el(?:f|ven|vish)\w*|fey|fairy"), ("wild", r"goblin\w*|orc\w*|kobold\w*|bugbear\w*|ogre\w*|gnoll\w*|troll\w*|barbarian\w*|tribal|primitive|savage|lizard\w*"),
          ("holy", r"temple|church|chapel|cathedral|holy|shrine|abbey|monaster\w+|priest\w*"), ("royal", r"king\w*|queen\w*|royal\w*|emperor\w*|prince\w*|throne|palace|regal|majest\w*"),
          ("poor", r"poor|slum\w*|shabby|beggar\w*|run down|rundown|shack|hovel|hut|squalid|bandit\w*|thie\w+|smuggler\w*"),
          ("rich", r"rich|noble\w*|lord\w*|lady|wealthy|grand|luxur\w*|lavish|castle\w*|manor|mansion|elegant|opulent|duke|baron|count|fancy"))


def style_of(*words):
    """The style that the words ask for, the first words before the later ones"""
    for text in words:
        for style, said in STYLES:
            if re.search(rf"\b(?:{said})\b", str(text).lower().replace("_", " ")):
                return style
    return "plain"


def style_seen(codes):
    """The style of what stands in a room already, or "". What several styles have tells less"""
    many = collections.Counter()
    for code in codes:
        those = [style for style, own in STYLE_OF.items() if code in own]
        many.update({style: 1 / len(those) for style in those})
    return max(STYLE_OF, key=lambda style: many[style]) if many else ""


GOES_FOR = "AU_GOES_FOR"  # the variable of a placed thing that says what it is there, where its look doesn't tell: the game has no bar and no counter, so a table is one


def serves(code, role):
    """Whether this blueprint is one of those for a role"""
    return any(code == one.partition("@")[0] for codes in ROLES.get(role, {}).values() for one in codes)


ROLES = {
    "throne": {"*": ("x0_thronewood",), "royal": ("plc_thronegood",), "dark": ("plc_throneevil",), "dwarf": ("plc_thronegood",), "drow": ("plc_throneevil",)},
    "armchair": {"*": ("x0_thronewood",)},
    "chair": {"*": ("plc_chair",), "dwarf": ("nw_plc_dwarfchar",), "drow": ("nw_plc_dwarfchar",), "elf": ("plc_chair",), "poor": ("plc_stool", "tm_pl_stool01"), "wild": ("plc_stool",)},
    "stool": {"*": ("plc_stool", "tm_pl_stool01")},
    "bench": {"*": ("plc_bench",), "royal": ("x3_plc_bench003@0.8",), "rich": ("x3_plc_bench003@0.8",), "dwarf": ("nw_plc_dwarfbnch",), "poor": ("x3_plc_bench001",), "wild": ("x3_plc_bench001",)},
    "pew": {"*": ("x3_plc_bench003",)},
    "couch": {"*": ("plc_couch",)},
    "long table": {"*": ("x3_plc_table002",), "royal": ("tm_pl_tablelong@0.8",), "rich": ("tm_pl_tablelong@0.8",), "dwarf": ("nw_plc_dwarftabl",), "drow": ("nw_plc_dwarftabl",)},
    "table": {"*": ("plc_table",), "rich": ("x3_plc_table001",), "dwarf": ("nw_plc_dwarftabl",), "drow": ("x3_plc_table001",)},
    "round table": {"*": ("x2_plc_tablernd", "tm_pl_tablepoor"), "royal": ("tm_pl_tablefancy",), "rich": ("tm_pl_tablefancy", "tm_pl_tablestand")},
    "side table": {"*": ("plc_table",), "rich": ("x3_plc_table001",)},
    "sideboard": {"*": ("plc_cabinet",), "rich": ("plc_cabinet", "plc_chstdrwrs"), "poor": ("plc_chstdrwrs",), "wild": ("plc_box1",)},
    "wardrobe": {"*": ("plc_armoire",), "rich": ("plc_cabinet", "plc_armoire")},
    "night table": {"*": ("plc_box1@0.8",), "royal": ("plc_chstdrwrs@0.5",), "rich": ("plc_chstdrwrs@0.5",), "poor": ("plc_box1@0.8",)},
    "drawers": {"*": ("plc_chstdrwrs",)},
    "bookcase": {"*": ("plc_bookshelf",), "royal": ("x0_bookcase2", "x0_bookcase03"), "rich": ("x0_bookcase03", "plc_bookshelf")},
    "desk": {"*": ("plc_desk",), "royal": ("x0_librarydesk",), "rich": ("x0_librarydesk", "plc_desk"), "poor": ("plc_table",)},
    "bed": {"*": ("plc_bed",), "royal": ("tm_pl_postbed",), "rich": ("x0_beddouble",), "dwarf": ("nw_plc_dwarfbed",), "poor": ("plc_cot",), "wild": ("x0_bearskinrug1",)},
    "large bed": {"*": ("x0_beddouble",), "royal": ("tm_pl_postbed",), "poor": ("plc_bed",)},
    "bunk": {"*": ("x2_plc_bunkbed",), "poor": ("plc_cot",), "dwarf": ("nw_plc_dwarfbed",)},
    "fireplace": {"*": ("tm_pl_fireplace2@0.62",), "rich": ("tm_pl_fireplace1@0.62",)},
    "campfire": {"*": ("plc_campfrwpot",)},
    "banner": {"*": ("x3_plc_flgrav06",), "royal": ("x3_plc_wbanner3",), "rich": ("x3_plc_wbanner4",), "dark": ("x3_plc_flgcyric2",), "drow": ("x3_plc_flglolth2",), "holy": ("x3_plc_flgtorm2",), "elf": ("x3_plc_flgstag7",)},
    "great banner": {"*": ("x3_plc_wbanner1",), "royal": ("x3_plc_wbanner2",), "drow": ("x3_plc_flglolth2",)},
    "painting": {"*": ("x0_painting", "x0_painting2", "dd_pl_paint1")},
    "trophy": {"*": ("tm_pl_trophydeer", "tm_pl_trophyboar", "tm_pl_trophybear", "x0_hangshield")},
    "shield": {"*": ("x0_hangshield",)},
    "torch": {"*": ("x3_plc_torch003",)}, "standing torch": {"*": ("plc_freetorch",)},
    "broken chair": {"*": ("x0_brokenchair1", "x0_brokenchair2", "x0_brokenchair3", "x0_brokenchair4")}, "lantern": {"*": ("tm_pl_lantern01",)}, "market stall": {"*": ("x3_plc_market",)},
    "standing light": {"*": ("plc_candelabra",), "poor": ("plc_brazier",), "dark": ("plc_brazier",), "dwarf": ("x3_plc_brazier",), "wild": ("plc_brazier",)},
    "brazier": {"*": ("plc_brazier",), "royal": ("x3_plc_brazier",), "rich": ("x3_plc_brazier",)},
    "statue": {"*": ("x3_plc_statuec", "plc_statue1"), "royal": ("x3_plc_statuec",), "dark": ("nw_stat_garg",), "drow": ("nw_stat_garg",), "dwarf": ("tm_pl_statdwarfl@0.7",), "elf": ("x2_plc_statue_la",), "holy": ("x2_plc_statue_f", "x3_plc_statuec")},
    "plant": {"*": ("tm_pl_vasefrngrn@0.55", "plc_pottedplant@0.7"), "royal": ("tm_pl_vasefrnblu@0.55",), "dark": ("plc_urn@0.7",), "drow": ("plc_urn@0.7",), "dwarf": ("plc_urn@0.7",), "poor": ("plc_barrel",)},
    "flower bed": {"*": ("tm_pl_fwrred01", "tm_pl_fwrdaisy01", "tm_pl_fwryello01", "tm_pl_fwrpurp01")},
    "flowers": {"*": ("x0_vaseflower@0.45",), "royal": ("tm_pl_vasefwrblu@0.45",), "dark": ("tm_pl_candle05",)},
    "rug": {"*": ("x0_ruglarge",), "royal": ("x0_rugoriental",), "rich": ("x0_rugoriental", "tm_pl_rugorigrn1"), "dark": ("tm_pl_rugoriprp1",), "drow": ("tm_pl_rugoriprp1",), "elf": ("tm_pl_rugorigrn1",), "wild": ("x0_bearskinrug1",), "holy": ("tm_pl_rugoriblu1",)},
    "round rug": {"*": ("x0_roundrugorien",)},
    "runner": {"*": ("tm_pl_rugrectred",), "royal": ("x0_rugoriental2",), "rich": ("x0_rugoriental2",), "dark": ("tm_pl_rugoriprp2",), "drow": ("tm_pl_rugoriprp2",), "holy": ("tm_pl_rugoriblu2",), "elf": ("tm_pl_rugrectgrn",)},
    "plate": {"*": ("tm_pl_platestew", "tm_pl_platesteak", "x0_plate"), "poor": ("tm_pl_bowlwtstew", "tm_pl_bowlwtpeas")},
    "cup": {"*": ("tm_pl_mugbrnfl", "tm_pl_tnkrdpwtfl"), "royal": ("tm_pl_gbltgoldfl", "tm_pl_gbltjewlfl"), "rich": ("tm_pl_gbltsilvfl",), "poor": ("tm_pl_gbltwoodfl", "tm_pl_mugbrnfl")},
    "candle": {"*": ("tm_pl_candle05",), "royal": ("tm_pl_candle06",), "rich": ("tm_pl_candle06",), "poor": ("tm_pl_candle04",)},
    "food": {"*": ("x0_bread", "tm_pl_chswhelyel", "tm_pl_basket01"), "royal": ("x0_bread", "tm_pl_chsstakyel", "tm_pl_basket01", "tm_pl_chswholred"), "poor": ("x0_bread",)}, "roast": {"*": ("tm_pl_platesteak",)},
    "bottle": {"*": ("tm_pl_btlgreen", "tm_pl_btlclear"), "royal": ("tm_pl_btlblue", "tm_pl_btlgreen")},
    "books": {"*": ("x0_tomepile@0.6", "plc_bookpiles@0.6")}, "open book": {"*": ("x0_tome@0.6",)}, "maps": {"*": ("x0_maps@0.7",)},
    "stove": {"*": ("plc_woodoven",)}, "cauldron": {"*": ("x0_cauldron@0.7",)}, "keg": {"*": ("plc_keg",)}, "meat": {"*": ("tm_pl_meatrack1@0.6",)}, "sacks": {"*": ("plc_sacks",)}, "firewood": {"*": ("plc_woodpile",)},
    "pots": {"*": ("tm_pl_potclaylg", "tm_pl_potclaymed", "x3_plc_jars001")},
    "barrel": {"*": ("plc_barrel", "x3_plc_barrel1", "x3_plc_barrel2")}, "barrels": {"*": ("x3_plc_barrel3", "tm_pl_brlstack1")}, "crate": {"*": ("plc_box1", "plc_box2", "plc_box3", "plc_box4", "x2_easy_crate2")},
    "chest": {"*": ("plc_chest1",), "royal": ("x3_plc_chest001",), "rich": ("plc_chest2",), "poor": ("plc_chest4",)},
    "weapon rack": {"*": ("plc_weaponrack",)}, "shield rack": {"*": ("x3_plc_srack001",)}, "lances": {"*": ("x3_plc_lance001",)}, "dummy": {"*": ("plc_cmbtdummy",)}, "target": {"*": ("plc_archtarget",)},
    "anvil": {"*": ("plc_anvil",)}, "forge": {"*": ("plc_forge",)}, "trough": {"*": ("plc_watertrough",)}, "sawhorse": {"*": ("plc_sawhorse",)},
    "altar": {"*": ("plc_altrgood",), "dark": ("plc_altrevil",), "drow": ("x2_plc_drowaltar",), "dwarf": ("plc_altrneutral",), "wild": ("plc_altrneutral",)},
    "lectern": {"*": ("plc_lecturn",)}, "pedestal": {"*": ("plc_pedestal",), "royal": ("x3_plc_pedsword",)},
    "coffin": {"*": ("plc_sarco2", "plc_sarco1"), "royal": ("x3_plc_sarcoph",), "rich": ("x3_plc_sarcoph",), "dark": ("x3_plc_sarcoph",)}, "tomb": {"*": ("x0_tomb",)}, "urn": {"*": ("plc_urn@0.7",)},
    "alchemy": {"*": ("plc_alchapprtus", "x3_plc_alchem1", "x3_plc_alchem2")}, "glass": {"*": ("x2_plc_stube",)}, "orb": {"*": ("x3_plc_mage001",)}, "globe": {"*": ("x0_globe",)}, "telescope": {"*": ("x0_telescope",)},
    "harp": {"*": ("tm_pl_harp01",)}, "lute": {"*": ("tm_pl_lutesunb",)}, "drum": {"*": ("tm_pl_drum01", "tm_pl_drum02")}, "easel": {"*": ("plc_pntingeasel",)}, "loom": {"*": ("x0_loom",)}, "birdcage": {"*": ("plc_birdcage",)},
    "mirror": {"*": ("x2_plc_mirror",)}, "wall map": {"*": ("tm_pl_wmapwall@0.6",)}, "dartboard": {"*": ("x3_plc_dartbrd",)}, "window": {"*": ("x3_plc_wind010",), "poor": ("x3_plc_wind014",)},
    "cloth": {"*": ("plc_bltofcloth",)}, "scales": {"*": ("x0_scales@0.6",)}, "hay": {"*": ("plc_haybundle", "x3_plc_hayb001")}, "wheelbarrow": {"*": ("x0_wheelbarrow",)}, "footstool": {"*": ("plc_footstool", "x0_ottoman")},
    "bar": {"*": ("x3_plc_table002",), "rich": ("x0_librarydesk",), "drow": ("x2_plc_drowbar",)}, "counter": {"*": ("x3_plc_table001",), "poor": ("plc_table",)}, "cage": {"*": ("x3_plc_cage001", "plc_humancage")},
    "torture": {"*": ("plc_torture1", "plc_torture2")}, "treasure": {"*": ("plc_treasuremed", "plc_treasurelrg", "plc_treasuresml")}, "bedroll": {"*": ("plc_bedrolls",)}, "log": {"*": ("x3_plc_log001",)},
    "mushrooms": {"*": ("x3_plc_mshroom3", "x3_plc_mshroom6", "nw_plc_mushroom2")}, "rock": {"*": ("nw_plc_rock1", "nw_plc_rock3", "nw_plc_rock5")}, "skeleton": {"*": ("x3_plc_skelwar", "x3_plc_skelmage", "nw_pl_skeleton")},
    "skull pole": {"*": ("x0_skullpole",)}, "wagon wheel": {"*": ("plc_wagonwheel",)}, "great statue": {"*": ("x2_plc_statue_h",), "elf": ("x2_plc_statue_la",), "dwarf": ("tm_pl_statdwarfl",), "dark": ("x3_plc_gg001",)},
    "fish": {"*": ("tm_pl_rackfish01",)}, "vat": {"*": ("tm_pl_vatch@0.7",)}, "scroll": {"*": ("x2_plc_book2@0.6",)}, "crystal": {"*": ("x2_plc_crystal",)}, "fountain": {"*": ("plc_fountain",)},
    "crystal ball": {"*": ("x2_plc_cball",)}, "bones": {"*": ("plc_bones",)}, "skulls": {"*": ("plc_pileskulls",)}, "web": {"*": ("x2_plc_web",)},
    "corpse": {"*": ("plc_corpse1", "plc_corpse2")}, "egg": {"*": ("nw_plc_trogegg",)}, "nest": {"*": ("tm_pl_nestlgmt",)}, "nest with eggs": {"*": ("tm_pl_nestlgegg",)}, "bear skin": {"*": ("x0_bearskinrug1",)}, "chandelier": {"*": ("x0_chandelier",)},
    "smoke": {"*": ("tm_pl_smoke_plum",)}, "pyre": {"*": ("plc_plaguepyre",)},
}


# what people say to them, where that is more than their name
CALLED = {
    "armchair": "arm ?chairs?", "broken chair": "(?:broken|smashed|shattered|splintered|ruined)(?: (?:old|wooden|dusty))? (?:chairs?|stools?|seats?)", "chair": "chairs?|seats?", "bench": "bench(?:es)?", "couch": "couch(?:es)?|sofas?|settees?|divans?", "long table": "(?:long|large|big|great|high|banquet(?:ing)?|dining|feast(?:ing)?) tables?",
    "side table": "side ?tables?", "sideboard": "sideboards?|cupboards?|cabinets?|buffets?", "wardrobe": "wardrobes?|armoires?", "night table": "night ?(?:tables?|stands?)|bedside tables?", "drawers": "(?:chests? of )?drawers|dressers?|commodes?",
    "bookcase": "book ?(?:cases?|shel(?:f|ves))|shel(?:f|ves)", "desk": "desks?|writing tables?", "large bed": "(?:large|big|great|double|four ?poster|canopy|royal|king ?size(?:d)?) beds?", "bunk": "bunks?(?: beds?)?",
    "fireplace": "fire ?places?|hearths?|chimneys?|mantel ?(?:pieces?|shel(?:f|ves))|mantels?(?! clock)", "campfire": "camp ?fires?|bon ?fires?|fire ?pits?", "banner": "banners?|flags?|tapestr(?:y|ies)", "great banner": "(?:great|large|big|huge) (?:banners?|flags?)",
    "painting": "paintings?|pictures?|portraits?", "trophy": "troph(?:y|ies)|(?:stuffed|animal|boar|deer|stag|mounted) heads?|antlers", "torch": "torch(?:es)?", "standing torch": "(?:standing|free[- ]?standing|tall) torch(?:es)?|torch ?(?:stands?|posts?)|torch(?:es)? on (?:poles?|posts?|stands?)", "lantern": "(?:(?:street|hanging|paper|standing) )?lanterns?(?: on (?:poles?|posts?))?|street ?(?:lamps?|lights?)", "market stall": "(?:(?:market|food|fish|fruit|merchants?'?) )?stalls?|(?:market )?(?:booths?|stands?(?= of ))", "standing light": "candelabr\\w+|candle ?(?:stands?|sticks?|holders?)|standing lights?|lamps?",
    "brazier": "braziers?|fire ?bowls?", "statue": "statues?|sculptures?", "great statue": "(?:great|large|big|huge|giant) statues?", "plant": "(?:potted )?plants?|ferns?", "flower bed": "flower ?beds?|(?:beds|fields?) of (?:\\w+ )?(?:flowers|roses|tulips|lilies)", "flowers": "(?:flower|floral) (?:arrangements?|vases?|pots?)|(?:bouquets?|vases?|pots?) (?:of|with) (?:\\w+ )?(?:flowers|roses|lilies)|(?:(?:wild|white|red|pink|yellow|blue|fresh) ?)?(?:flowers?|roses?|lil(?:y|ies)|tulips?|daisies|bouquets?)|vases?|garlands?|wreaths?", "rug": "rugs?|carpets?",
    "round rug": "round (?:rugs?|carpets?)", "runner": "(?:long |red )?runners?|(?:red|long) carpets?", "plate": "plates?|dishes", "cup": "cups?|goblets?|mugs?|tankards?|chalices?", "food": "food|fruits?|breads?|cheese|pies?|cakes?|meals?", "roast": "(?:roast(?:ed)?|grilled|smoked|suckling) (?:(?:suckling|wild) )?(?:boars?|pigs?|hogs?|piglets?|pork|beef|lambs?|mutton|goose|geese|ducks?|chickens?|turkeys?|venison|deer|ox|hares?|rabbits?|pheasants?|swans?|hams?|meat)|roasts?|turkeys?|steaks?",
    "bottle": "bottles?|wine|potions?|elixirs?", "books": "books?|tomes?", "open book": "open books?", "stove": "stoves?|ovens?", "cauldron": "cauldrons?|kettles?", "keg": "kegs?|casks?", "meat": "meat|sausages?|hams?|carcass(?:es)?", "sacks": "sacks?|bags?",
    "firewood": "fire ?wood|wood ?piles?|piles? of wood", "pots": "pots?|jars?|jugs?", "crate": "crates?|box(?:es)?", "chest": "(?:treasure )?chests?|trunks?|strong ?box(?:es)?", "weapon rack": "(?:weapons?|swords?|axes?) ?racks?|(?:wooden |iron |long |old )?racks? (?:with|of|full of|for) (?:[\\w-]+ ){0,2}?(?:swords?|spears?|axes|weapons?|blades?|bows|halberds?|maces?|pikes?|daggers?|lances?|arms)(?:(?:,| and|, and) (?:[\\w-]+ ){0,1}?(?:swords?|spears?|axes|weapons?|blades?|bows|halberds?|maces?|pikes?|daggers?|lances?|shields?))*",
    "shield rack": "(?:shields?|armou?r) ?(?:racks?|stands?)", "lances": "lances?|spears?|pole ?arms?|halberds?", "dummy": "(?:training |combat )?dumm(?:y|ies)", "target": "(?:archery )?targets?", "trough": "(?:water ?)?troughs?", "sawhorse": "saw ?horses?",
    "lectern": "lecterns?|pulpits?|podiums?", "pedestal": "pedestals?|plinths?", "coffin": "coffins?|caskets?", "tomb": "sarcophag\\w+", "alchemy": "alchem\\w+(?: tables?| stations?| benches)?|apparatus", "glass": "flasks?|vials?|test ?tubes?|beakers?",
    "lute": "lutes?|mandolins?", "loom": r"(?:looms?|spinning wheels?)(?!s| (?:over|above|large|ahead|behind|up|out of|in the (?:distance|dark|mist|fog))\b)", "birdcage": "bird ?cages?", "wall map": "(?:wall |war )?maps?", "maps": "maps? on the tables?", "dartboard": "dart ?boards?", "cloth": "cloths?|fabrics?|textiles?", "hay": "hay|straw",
    "wheelbarrow": "wheel ?barrows?", "footstool": "foot ?stools?", "bar": "bars?(?: counters?)?", "torture": "torture (?:racks?|devices?|tables?|wheels?)|iron maidens?|stocks|pillor(?:y|ies)", "treasure": "treasures?|(?:(?:piles?|heaps?|mounds?|mountains?) of )?(?:gold|coins)|(?:dragon )?hoards?|riches|jewels?",
    "corpse": "corpses?|dead bod(?:y|ies)", "forge": "forges?|furnaces?|smelters?|kilns?", "nest with eggs": "nests? (?:with|full of) (?:\\w+ )?eggs", "pyre": "(?:funeral )?pyres?", "smoke": "(?:plumes? of )?smoke",
    "bear skin": "(?:bear|wolf|deer|animal|fox|fur) ?(?:skins?|hides?|pelts?)(?: rugs?)?|fur rugs?|(?<!the )skins(?= on the floor)",
    "bedroll": "bed ?rolls?|sleeping ?(?:bags?|mats?)|(?<!with a )(?<!with )(?<!in a )(?<!under a )(?<!horse )blankets?", "mushrooms": "mushrooms?|fung(?:us|i)", "rock": "rocks?|boulders?", "skeleton": "skeletons?", "skull pole": "skull poles?|totems?", "bones": "bones?", "skulls": "skulls?", "web": "(?:cob|spider ?)webs?", "fish": "fish",}
CALLED = {role: CALLED.get(role, f"{role}s?") for role in ROLES}
# what a style has and a plain room doesn't
STYLE_OF = {style: {code.partition("@")[0] for styles in ROLES.values() for code in styles.get(style, ())} - {code.partition("@")[0] for styles in ROLES.values() for code in styles["*"]}
            for style in ("royal", "rich", "dark", "dwarf", "drow", "elf", "holy", "wild", "poor")}
ROLE_OF = {code.partition("@")[0]: role for role, styles in reversed(ROLES.items()) for codes in styles.values() for code in codes}
CODES_OF = {role: {code.partition("@")[0] for codes in styles.values() for code in codes} for role, styles in ROLES.items()}
ROLES_OF = {code: tuple(role for role, codes in CODES_OF.items() if code in codes) for code in ROLE_OF}  # all that it is used as: the same chair is an armchair at a fire and a throne in a hall
# "on the left", "at the right wall", "on the left-hand side of the hall": a side of the room, as whoever comes in sees it. "To the right of the door" and "the left hand" are something else
SIDE = (r"(?P<side>left|right)(?:[ -]hand(?=\s+(?:side|wall)\b))?(?:\s+(?:side|wall))?(?=\s*(?:$|[^\w\s]|of\s+(?:the|this|that|its)\s+(?:[\w'’-]+\s+)?(?:room|hall|chamber|chapel|church|temple|tavern|inn|kitchen|cellar|cave|cavern|"
        r"library|shop|cell|crypt|tomb|barn|stable|house|hut|smithy|court(?:room)?)\b|(?:and|or|but|while|with|who|that|which|where|there|in|on|at|by|near|beside|behind|before|under|for|from|to|as|is|are|an?|the|his|her|its|their|"
        r"some|several|many|one|two|three|four|five|six|seven|eight|nine|ten|\d+|stands?|lies?|hangs?|leans?|rests?|burns?|sits?|kneels?|waits?|sleeps?|works?|talks?|plays?|reads?|weeps?|prays?)\b))")
UNNAMED = SIDE.replace("?P<side>", "?:")  # for a pattern that has it more than once
NEXT_TO = rf"(?:to|on|at) the (?!{UNNAMED})(?:left|right)(?:[ -]hand)?(?: side)? of"  # "to the right of the bed" is beside it: which side of a bed is its right one nobody agrees on
TO_A_SIDE = rf"to(?=\s+the\s+{UNNAMED})"  # "to the left stands a guard": as "on the left"
LEFT_OR_RIGHT = re.compile(rf"\b{SIDE}", re.I)
# ways to say where something stands
WHERE = (("corner", r"corners?"), ("door", r"(?:doors?|doorways?|entrances?|ways? in)"), ("head", r"(?:head|end|back|far (?:end|side|wall))"), ("middle", r"(?:middle|cent(?:er|re))"), ("top", r"(?:tables?|desks?|altars?|bar|counters?)"), ("left", rf"(?=left){UNNAMED}"), ("right", rf"(?=right){UNNAMED}"), ("wall", r"walls?"), ("circle", r"(?:circle|ring)"))

LIES = (rf"(?:\b(?:on|to|at|along|against|by)\s+(?:the|its)\s+(?:(?:far|very)\s+)?{UNNAMED}|"
        r"\b(?:all )?(?:along|against|at|by|near|beside|next to|close to|(?:on|at) (?:both|either|each) sides? of|in|around|before)\s+(?:(?:the|its|all|each|every|both|an?|one|two|four|far|back|side|long|opposite|other|(?:left|right)(?:[ -]hand)?(?=\s+corner))\s+)*(?:walls?|corners?" rf"(?:\s+(?:on|to|at)\s+the\s+{UNNAMED})?" r"|middle|cent(?:er|re)|doors?|doorways?|entrances?|way in|head|end)|\bin\s+an?\s+(?:(?:wide|large|big|small|tight|half)\s+)?(?:circle|ring)\b(?!\s+(?:of|around|round)\b))"
        r"(?![\w'’-])")  # how something shall lie in a room, whichever room that is
CORNER_OF = re.compile(rf"\b(?P<before>left|right)(?:[ -]hand)?\s+corners?\b|\bcorners?\s+(?:on|to|at)\s+the\s+(?:far\s+)?{SIDE.replace('side>', 'after>')}", re.I)
PLACE_AHEAD = re.compile(rf"(?:^|[,;:.]|\b(?:and|while|but)\b)\s*(?P<place>{LIES})(?:\s+(?!(?:and|or|with|both|each)\b)[\w'’-]+){{1,6}}\s+$")  # "in the middle of the room stands a large"


AT_REST = r"(?:stands?|lies?|lay|hangs?|leans?|rests?|burns?|is|are)"
OF_ROOM = r"(?:\s+of\s+(?:the|this|that|its|his|her|their)\s+(?:(?!(?:and|with|where|while|that|which|who)\b)[\w'’-]+\s+)?(?!" + AT_REST + r"\b)[\w'’-]+)?"  # "in the middle of the great hall"
OF_ITS_ROOM = "(?:" + "|".join(rf"(?<={part})" for part in "side wall left right corner middle center centre end head back".split()) + r")\s+of\s+the\s+[\w'’-]+"  # behind "in the middle" and its like: only whose middle it is
COUNTED = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
LISTED = (r"(?:(?:an?|some|several|many|two|three|four|five|six|seven|eight|nine|ten|\d+)\s+(?:(?!(?:and|with)\b)[\w'’-]+\s+){0,2}?(?!(?:and|with)\b)[\w'’-]+(?:\s*,\s*(?:and\s+)?|\s+and\s+))*$")  # "in the corner stand a barrel and a chest"
BEFORE_IT = re.compile(rf"(?:^|[.;,:!?\n]|\b(?:and|while|but)\b)\s*(?P<at>(?:(?:up)?on\s+(?:(?:the|its|all|each|every|both|one|far|back|side|long|opposite|other|four)\s+)*(?:walls?|floors?|ground)(?![\w'’-])|{LIES}){OF_ROOM})(?:\s*,?\s+(?:there\s+)?{AT_REST}\s+|\s+)"
                       rf"{LISTED}", re.I)  # "on the left stands a fountain", and then "on the right a statue"
AFTER_IT = re.compile(rf"(?:\s+with\s+(?:(?!\b{AT_REST}\b)[^.;,:!?\n])+?\s+(?={AT_REST}\b)|\s+)(?:(?:who|that|which)\s+)?(?:{AT_REST}\s+)?(?P<at>{LIES}(?:{OF_ROOM}(?=\s*(?:$|[.;,:!?\n]|\b(?:and|with|where|while|that|which|who|but)\b)))?)", re.I)


BEGUN = re.compile(rf"(?:^|[.;:!?\n])\s*{LISTED}", re.I)
GOES_ON = re.compile(rf"(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)(?:an?|some|several|many|{'|'.join(COUNTED)}|\d+)\s+(?:(?!(?:and|with)\b)[\w'’-]+\s+){{0,2}}?(?!(?:and|with)\b)[\w'’-]+)+(?=\s+(?:stand|lie|hang|lean|rest|burn|are)\b)", re.I)


def past_list(text, start, end):
    """Where the list ends in which something is named: what is said behind it holds for each of them. "A cart and a barrel stand by the road" was a barrel by the road, and a cart anywhere"""
    hit = GOES_ON.match(text, end) if BEGUN.search(text[:start]) else None
    return hit.end() if hit else end


def laid(text, start, end):
    """Where in the room something is said to be, whose name stands there in the text: (the words, where they begin), or None. "In the middle stands a statue" and "a barrel stands in the corner" """
    after, before = AFTER_IT.match(text, past_list(text, start, end)), BEFORE_IT.search(text[:start])
    if after and re.search(rf"\bwith\s+{LISTED}", text[:start], re.I) and re.match(rf"\s+{AT_REST}\b", text[end:], re.I):  # "a table with eight chairs stands in the middle": the table does
        return None
    hit = after or before
    return hit and (hit["at"], hit.start("at"))


def part_of(words):
    """The part of a room that these words mean, one of WHERE: "along the walls" -> "wall". A corner may have its side: "in the left corner" -> "corner left" """
    part = next((part for part, said in WHERE if re.search(rf"\b{said}\b", str(words), re.I)), "")
    side = CORNER_OF.search(str(words)) if part == "corner" else None
    return f"corner {(side['before'] or side['after']).lower()}" if side else part


SOMEBODY = "somebody"  # stands in a wish for whoever is named there: "behind somebody" is behind the judge, and who that is knows the one who asks


class Ask(NamedTuple):
    """A piece of furniture that was named"""
    role: str
    before: str  # the words before it, with its number
    more: bool  # there shall be several
    where: str  # "corner", "corner left", "door", "head", "middle", "top" (of a table), "wall", "beside throne", "before altar", "behind desk", "above fireplace", "rows 3" or ""


STABLED = re.compile(r"\b(?:stables?|barns?|byres?|horses?|pon(?:y|ies)|cows?|pigs?|cattle)\b")  # a stall in there is where an animal stands, and nothing is sold at it


HOLDS_A_BOOK = re.compile(r"\b(?:(?P<holds>holds?|holding|carr(?:y|ies|ying))|with)\s+(?:(?:an?|the|his|her|their|some|two|three|many)\s+)?(?:(?!(?:and|or|in|on|at|of|full|for)\b)[\w'’-]+\s+){0,2}?books?(?![\w'’-])"
                          r"(?:\s+of\s+(?:the\s+|an?\s+)?[\w'’-]+)?(?:\s+(?:in|under)\s+(?:his|her|their)\s+(?:hands?|arms?|laps?))?(?!\s+(?:that|which|about|to|for)\b)(?!\s*(?:,|,?\s*and)\s+(?:an?|his|her|the)\s)", re.I)


def books_held(text, begin=0, end=None):
    """The places where somebody holds a book, as matches. "A table with books" holds them for nobody, but who sits "at the table with a book" does"""
    for hit in HOLDS_A_BOOK.finditer(text, begin, len(text) if end is None else end):
        before = re.split(r"[.,;:!?\n]|\band\b", text[begin:hit.start()])[-1].lower().rstrip()
        if not spans(before) and not (re.search(r"books\b", hit[0], re.I) and spans(f"a {before.split()[-1]}" if before else "")):
            yield hit


IMAGES = ("painting", "statue", "great statue", "wall map")  # they show somebody, or a city
STUFF = r"(?:white|black|red|green|blue|grey|gray|pure|solid|polished|old|carved|cold|dark|pale|rough|fine)|marble|stone|granite|gold|silver|bronze|copper|brass|iron|steel|lead|wood|oak|ice|clay|jade|crystal|glass|ivory|bones?|obsidian|salt|sand|snow|armou?r"
OF_WHOM = re.compile(r"\s+(?:of|showing|depicting)\s+(?P<whom>(?:(?!(?:hang|stand|show)(?:s|ing)?\b|(?:is|are|was|were|lies|above|over|behind|before|beside|between|near|next|by|in|on|at|to|with|that|which|who|and|or|from|under|along|against|around)\b)[\w'’-]+(?:\s+|(?![\w'’-]))){1,7}"
                     r"(?:and\s+(?:(?:his|her|the)\s+)?(?:queen|king|wife|husband|lady|lord|sons?|daughters?|brothers?|sisters?|child(?:ren)?|family|horse|hound|dog)\b)?)", re.I)


def of_whom(text, end):
    """Whom a picture or a statue shows whose word ends there: a match of " of the late headmaster Corwin", or None. "A statue of white marble" shows nobody"""
    hit = OF_WHOM.match(text, end)
    return hit if hit and not re.fullmatch(rf"(?:(?:{STUFF})\s*)+", hit["whom"].strip(), re.I) else None


def on_pictures(text):
    """Where a text says what a picture or a statue shows -> [(start, end)]: nothing in there stands in the room"""
    return [hit.span() for _, end, role in spans(text.lower().replace("-", " ")) if role in IMAGES and (hit := of_whom(text, end))]


def shown(words):
    """The pictures and statues of somebody in these words -> [(Ask, "Portrait of the late headmaster Corwin")]"""
    text = str(words).replace("_", " ")
    asks, there = [ask for ask in asked(text) if ask.role in IMAGES], [(start, end) for start, end, role in spans(text.lower().replace("-", " ")) if role in IMAGES]
    names = [(hit := of_whom(text, end)) and f"{one_of(text[start:end].split()[-1]).capitalize()} of {' '.join(hit['whom'].split())}" for start, end in there]
    return [(ask, name) for ask, name in zip(asks, names) if name] if len(asks) == len(names) else []


def spans(text, more=None):
    """Where these words name furniture: [(start, end, role)]"""
    found = []
    for role, said in {**CALLED, **(more or {})}.items():
        if role == "market stall" and "market" not in text and STABLED.search(text):
            continue
        found += [(hit.end() - hit.start(), hit.start(), hit.end(), role) for hit in re.finditer(rf"\b(?:{said})\b", text)]
    kept = []
    for _, start, end, role in sorted(found, key=lambda one: (-one[0], one[1])):  # "a long table" isn't a table, too, and "a pair of barrels" are barrels
        if all(end <= a or start >= b for a, b, _ in kept) and not re.search(r"\b(?:before|behind|beside|near|by|at|on|under|over|above|around|facing|to|(?<!pair )(?<!couple )(?<!plenty )(?<!lots )(?<!lot )(?<!row )(?<!rows )(?<!line )(?<!lines )of) (?:the |a |an |each |every )?(?:\w+ )?$", text[:start]):
            kept.append((start, end, role))
    seen = [hit.span() for _, end, role in kept if role in IMAGES and (hit := of_whom(text, end))]  # "a painting of an old table" is no table
    return sorted(one for one in kept if not any(start <= one[0] < end for start, end in seen))


def whole_name(text, start, end):
    """Where a piece of furniture ends whose name goes on behind this place: "beside a rack" of "beside a rack with spears" """
    near = text[start:end + 80].lower()
    return max((start + hit.end() for said in CALLED.values() for hit in re.finditer(rf"\b(?:{said})\b", near) if hit.start() < end - start < hit.end()), default=end)


IN_A_ROW = re.compile(rf"(?:\b(?P<many>an?|one|{'|'.join(COUNTED)}|\d+|several|some|a few|the) )?\b(?:(?:long|short|neat|straight|orderly|tidy) )?(?:rows?|lines?) of (?P<rest>[^,;]*)$")


VESSEL = r"(?:buckets?|pails?|bowls?|basins?|dish(?:es)?|plates?|pots?|crocks?|jars?|cauldrons?|kettles?|baskets?|hampers?|mugs?|tankards?|cups?|goblets?|chalices?|(?:wash|bath)? ?tubs?)"  # what is in them belongs to them: "a bowl of soup"
UPRIGHT = re.compile(r"\b(?:pillars?|columns?|obelisks?|statues?|monoliths?|standing stones?|braziers?|candelabras?|lamp ?posts?|lanterns?|trees?)\b", re.I)  # these stand along an aisle, and no row of them across it
CARRIES = re.compile(r"\b(?:pillars?|columns?)\b", re.I)  # and these do so if nobody says how: at least four of them
IN_ROWS = re.compile(rf",?\s*(?:(?:that|which)\s+)?(?:(?:stand(?:s|ing)?|arranged|set up|lined up)\s+)?in\s+(?:(?P<many>an?|one|{'|'.join(COUNTED)}|\d+)\s+)?(?:(?:long|short|neat|straight|orderly|tidy)\s+)?(?:rows?|lines?)\b(?!\s+of\b)", re.I)  # "six pillars in two rows"

ROWS_OF = re.compile(rf"^(?P<name>[^,.;:]{{1,40}}:\s*)?(?P<many>an?|one|{'|'.join(COUNTED)}|\d+)\s+(?:(?:long|short|neat|straight|orderly|tidy)\s+)?(?:rows?|lines?)\s+(?:of|with)\s+(?:(?P<each>{'|'.join(COUNTED)}|\d+)\s+)?", re.I)  # "two rows of four pillars"


def number_of(word):
    return int(word) if str(word).isdigit() else COUNTED.get(str(word).lower(), 1)


def in_rows(words):
    """("8 pillars", 2) of "two rows of four pillars" and ("six pillars", 2) of "six pillars in two rows": how many there are and in how many rows. Without any: (words, 0)"""
    if hit := ROWS_OF.match(words):
        rows = number_of(hit["many"])
        return f"{hit['name'] or ''}{rows * (number_of(hit['each']) if hit['each'] else 4 if rows == 1 else 3)} {words[hit.end():]}", rows
    if hit := IN_ROWS.search(words):
        return f"{words[:hit.start()]}{words[hit.end():]}", number_of(hit["many"]) if hit["many"] else 2
    return words, 0


def rows_said(before):
    """("six ", 1) of "a row of six " and ("wooden ", 3) of "three rows of wooden ": the words before a piece without its rows, and how many rows. Without any: (before, 0)"""
    if not (hit := IN_A_ROW.search(before)):
        return before, 0
    many = hit["many"] or ""
    return before[:hit.start()] + hit["rest"], int(many) if many.isdigit() else COUNTED.get(many, 1 if re.search(r"\b(?:row|line) of ", hit[0]) else 3)


def asked(words, more=None):
    """The furniture that these words name: [Ask]. more: {role: what it is called} of others, a role such as "gong=plc_gong" is that blueprint"""
    text, out = str(words).lower().replace("_", " ").replace("-", " "), []
    text = re.sub(rf"\b{NEXT_TO}\b", "beside", text)
    kept = spans(text, more)
    ahead = [PLACE_AHEAD.search(text[:start], kept[n - 1][1] if n else 0) for n, (start, _, _) in enumerate(kept)] + [None]  # "on the left a statue, on the right a chest": each has its place before it
    for n, (start, end, role) in enumerate(kept):
        rest = (ahead[n]["place"] + ", " if ahead[n] else "") + text[end:ahead[n + 1].start() if ahead[n + 1] else kept[n + 1][0] if n + 1 < len(kept) else None]
        where = next((where for where, said in WHERE if re.search(rf"\b(?:in|at|on|by|near|along|against|beside|next to|flanking|around|each|every|to)\b[^,;]*?\b{said}\b", rest)), "")
        where = part_of(rest) if where == "corner" else where  # with its side, if it has one
        if beside := re.search(r"\b(beside|next to|flanking|near|by|before|in front of|behind|around|above|over)\b (?:the |a |an |each )?(\w+(?: \w+){0,2})", rest):
            called = lambda text: next((role for role, said in (*sorted(CALLED.items(), key=lambda one: -len(one[1])), (SOMEBODY, SOMEBODY)) if re.match(rf"(?:{said})\b", text)), None)
            other = called(beside[2]) or called(beside[2].partition(" ")[2])  # "around a big campfire"
            where = f"{ {'before': 'before', 'in front of': 'before', 'behind': 'behind', 'above': 'above', 'over': 'above', **({'around': 'around'} if other == SOMEBODY or other and not (role in SEATS and other in AT_IT) else {})}.get(beside[1], 'beside')} {other}" if other else where
        before, rows = rows_said(text[kept[n - 1][1] if n else 0:start])
        out.append(Ask(role, before, bool(re.search(r"(?<!s)(?<!stock)s$|benches|boxes|leaves|shelves|ies$", text[start:end])) and role not in ("drawers", "sacks", "pots", "bones", "skulls"), f"rows {rows}" if rows and where != "wall" else where))
    return out


def pick(role, style, deal, number=None, own=None):
    """A blueprint and its scale for a role: the ones of the style, or what suits it most. number: always the same one for the same number. "gong=plc_gong" is that blueprint. own: other ones than those of ROLES"""
    if "=" in role:
        code, _, scale = role.partition("=")[2].partition("@")
        return code, float(scale or 1)
    those = (own or ROLES)[role]
    codes = next((those[name] for name in (style, *LIKE.get(style, ())) if name in those), those["*"])
    code, _, scale = (codes[number % len(codes)] if number is not None else deal.choice(codes)).partition("@")
    return code, float(scale or 1)


# ---- names of the palette in what people say ---------------------------------------------------
VAGUE = """box bar flame sign ground floor arrow light shadow store balcony door doorway window wall item object corner cage top shaft beam portal stairs rock rocks grass dirt
    water smoke dust hole patch tree trees bush bird fish invisible area house gate bridge path road tower ship building room cave pillar column rug carpet""".split()  # the area itself shows most of these


def one_of(word):
    """guards -> guard, fishermen -> fisherman, thieves -> thief, zombies -> zombie"""
    word = word.lower()
    if word.endswith(("gallows", "bellows", "stocks", "barracks", "crossroads", "headquarters")):  # one of them is called like several
        return word
    if word in ("zombies", "genies", "pixies", "brownies", "cookies", "pies", "ties", "magpies", "aunties"):
        return word[:-1]
    for end, one in (("men", "man"), ("lves", "lf"), ("rves", "rf"), ("ieves", "ief"), ("ies", "y"), ("sses", "ss"), ("ches", "ch"), ("shes", "sh"), ("xes", "x")):
        if word.endswith(end) and len(word) > len(end) + (end == "ies"):
            return word.removesuffix(end) + one
    return word[:-1] if word.endswith("s") and not word.endswith(("ss", "us", "is")) else word


def some_of(word):
    """The other way: trophy -> trophies, bench -> benches"""
    return word if word.endswith("s") else f"{word[:-1]}ies" if re.search(r"[^aeiou]y$", word) else f"{word}{'es' if word.endswith(('ch', 'sh', 'x')) else 's'}"


def names_in(rows):
    """{"dog": the word} of the plain names in a palette: what stands before the first comma, dash or bracket, if it is one or two words"""
    return {name for row in rows if (name := re.split(r"\s*(?:,|\(| - |\d)", row["path"][-1].lower())[0].strip()) and re.fullmatch(r"[a-z'-]{3,}(?: [a-z'-]{3,})?", name)}


def ready_made(sentence, placeables=()):
    """What the game has by itself of the thing that a sentence is about, in words that furnish knows, or "": "open book" for "a worn logbook with odd marks" """
    head = re.split(r"\b(?:with|of|in|on|that|which|who|and|for|from|near|by|at)\b|[,.;:(]", re.sub(r"^\W*(?:an?|the|some)\s+", "", sentence.lower()))[0].strip()
    those, words = sorted(names_in(placeables) - set(VAGUE), key=lambda one: (len(one), one), reverse=True), head.split()
    for text in (head, " ".join(words[-1:])):
        if roles := spans(text):
            its = text[slice(*roles[-1][:2])]
            whose = roles[-1][2] in IMAGES and of_whom(low := sentence.lower(), at + len(its) if (at := low.find(its)) >= 0 else 0)
            return its + whose[0].rstrip() if whose else its  # not any statue for that of a dragon
        if hit := next((name for name in those if re.search(rf"\b{re.escape(name)}s?$", text)), None):
            return hit
    last = one_of(words[-1]) if words else ""  # a logbook is a book
    if last in ("vegetable", "constable"):  # and these are no tables
        return ""
    return next((name for name in (*ROLES, *those) if len(name) > 3 and " " not in name and one_of(name) != last and last.endswith(one_of(name))), "")


ALIKE = {"rug": ("round rug", "runner"), "runner": ("rug",), "banner": ("great banner",), "chair": ("armchair", "throne", "stool"), "table": ("long table", "round table", "side table"), "bed": ("large bed", "bunk"), "statue": ("great statue",),
         "barrel": ("barrels", "keg"), "bench": ("pew",), "pew": ("bench",), "bar": ("counter",), "counter": ("bar",), "tomb": ("coffin",), "coffin": ("tomb",)}  # these count, too
SEATS, AT_IT = ("chair", "stool", "armchair", "bench"), ("long table", "table", "round table", "desk", "bar", "counter")  # what one sits on, and at what
# what has its back to a wall, if nobody says where it stands. A grand piano has none, and a small clock stands on something
AT_WALL = re.compile(r"\b(?:(?<!grand )(?<!concert )(?:pianos?|pianofortes?)|spinets?|clavichords?|organs?|book ?(?:cases?|shel(?:f|ves))|cabinets?|cupboards?|wardrobes?|(?<!mantel )(?<!table )clocks?|blackboards?|weapon racks?|crossed (?:swords|axes))\b", re.I)
BY_NAME = ("rug", "banner", "table", "bed", "barrel", "statue")  # whose others in ALIKE are called the same: a bunk is a bed, but a throne is no chair and a coffin no tomb


class Only(int):
    """How many of a thing there shall be, as a number that was said: "three chests" are three, whatever a treasury brings by itself. "Some" and "a chest" say none"""


def same(role):
    """The roles that a number for this one counts"""
    return {role, *(ALIKE.get(role, ()) if role in BY_NAME else ())}
