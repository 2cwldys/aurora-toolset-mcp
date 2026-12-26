"""What a sculpture begins with. A wish for a thing that the game has is begun with the game's own one, and nobody has to choose that: steps that build a body give it their size and material instead, and what they add is put
on the original. The original is a start and no mold: every step changes it, and "from scratch" or begin="from scratch" does without it."""
import functools
import re

import dress
import furniture
import hakbox
import maker
import meant
import modelbook
import modelbox
import paintbox
import palette
import skeletons
import steps as words
from typing import NamedTuple

from shelf import bench

PIECES = "lid", "door", "roof", "wheel", "handle", "head", "blade", "chimney"  # what a step may speak of although it isn't there
ANEW = "nothing", "new", "anew", "empty", "none"  # a small model says so without a thought in three of five wishes. It forgets the sculpture of before and still begins with the game's own thing
NOTHING = "scratch", "from scratch", "from nothing", "from the ground up"
SCRATCH = r"[,;:(]?\s*\b(?:built |made |all )?from (?:scratch|nothing|the ground up)\b\)?"
OF_STONE = r"\b(?:statues?|statuettes?|figurines?|sculptures?|idols?|pillars?|columns?|obelisks?|fountains?|altars?|tombs?|sarcophag\w+|grave\w*|wells?|ovens?|hearths?|fireplaces?|walls?|arch(?:es|way)?|boulders?|thrones?)\b"  # the rest is of wood, if nobody says it
STATUE = r"\b(?:statue|statuette|figurine|figure|sculpture|idol)s?\b"
# what steps call the parts of which they build a thing. The original has them already. A new such word is one more here
FRAME = set("base bottom body shaft column core main side wall leg foot feet front back top frame post pole trunk neck seat backrest armrest torso arm panel board plank stand pedestal plinth hull shell capital floor "
            "tabletop slab stem support beam rail hinge lock latch box chest cylinder block plate cube disc disk rod bed axle spoke tray barrel stave".split())
SIMPLE = {"box", "cylinder", "plate", "tube", "cone", "wedge", "outline", "profile", "path"}  # shapes of which a body is put together. A dome or a horn is meant
ALSO = {"chimney": ("post",), "leg": ("post",), "foot": ("post", "leg"), "tabletop": ("board",)}  # what the book of the game's models calls a piece by its form alone
BROKEN = r"\b(?:broken|ruined|wrecked|destroyed|shattered)\b"
SMOOTHED = {"hollow", "round", "smooth", "simpler"}  # what makes a body out of a plain box, and only spoils one that has its shape


# a word of the name that means a shape: what a step says that does it already, the step that does it otherwise, and whether that comes first. A new such word is one more row
SHAPES = ((r"\b(?:round|circular)\b", r"\bround\b(?! the edges)", "make everything round", True), (r"\btwisted\b", r"\btwist", "twist everything 120 degrees", True),
          (r"\b(?:leaning|crooked|tilted|lopsided)\b", r"\b(?:tilt|lean|turn)", "tilt everything 7 degrees to the left", False), (r"\b(?:tapering|tapered)\b", r"\btaper", "taper the top of everything to 65%", True),
          (r"\bbent\b", r"\b(?:bend|bent|curve)", "bend the top of everything forward 40 degrees", True), (r"\b(?:cracked|crumbling)\b", r"\bcrack", "add cracks to everything", False),
          (r"\b(?:broken|ruined|shattered|damaged)\b", r"\b(?:cut|remove|break|crack|trim|tilt|take off)", "add cracks to everything", False))
SAME = {"column": "pillar", "gravestone": "headstone", "tombstone": "headstone", "grave": "headstone", "boat": "rowboat", "cart": "wagon", "handcart": "wagon", "trebuchet": "catapult", "war machine": "catapult", "siege engine": "catapult", "siege weapon": "catapult", "shrine": "pedestal", "bookcase": "bookshelf", "lantern": "tm_pl_lantern03", "armchair": "x0_bigchair", "tomb": "plc_sarco3", "crypt": "plc_sarco3",
        "hearth": "fireplace", "candlestick": "candelabra", "urn": "vase", "sarcophagus": "plc_sarco3"}  # what the game has under another name only, or its blueprint
WOMEN = r"\b(?:wom[ae]n|lady|ladies|maiden|girl|goddess|queen|princess|priestess|duchess|nymph)\b"  # the game has a statue of one. The creatures of the game that are women wear painted clothes
FIGURES = {"x2_plc_statue_f": (("post", "post2"), (-0.01, -0.29, 0.96))}  # statues in one piece: what lies in the hand, and where something else stands in it
HAS = {"plc_signpost": {"arm": 2, "board": 2}, "x3_plc_boat001": {"oar": 2}, "plc_thronegood": {"armrest": 2}, "x0_thronewood": {"armrest": 2}, "x0_bigchair": {"armrest": 2}}  # what one sees of an original, and no piece is called so
ODD = ((r"^plc_altrgood$", r"\bhand\b"), (r"altrneutral|^x0_altar", r"\b(?:rough|druid|nature|old|rock|ancient)"), (r"evlaltar|altrevil", r"\b(?:evil|dark|demon|devil|unholy|sacrific|horn|blood|bone|cult)"), (r"^tm_pl_bigdoor", r"\b(?:gate|castle|double)"), (r"trapdoor|_tdoor|_sec_|woodgrate", r"\b(?:trap|secret|hatch)"))  # (blueprints that nobody means who says altar or door, the words with which they are meant)
HEAP = r"(?:(?:large|big|huge|small|high) )?(?:pile|heap|stack|hoard|mound|tower)s? of "


class Recipe(NamedTuple):
    """What the game has nothing like, from plain shapes. {0} is the material"""
    words: str       # the end of its name
    unless: str      # with these words in the wish the game has the right one
    of: str          # its material, if nobody says it
    steps: tuple
    put: str = ""    # where something without a place goes


BOARD = "add a box called {1} board at 0, 0, {2}, 1.42 m wide, 0.38 m deep, 0.05 m high, {0}"
RECIPES = (
    Recipe(r"(?<!book)(?<!book )(?:shelf|shelves|rack|cupboard without doors)$", r"\bbooks?\b|\b(?:weapon|sword|shield|spear|axe|lance|armou?r|torture|fish|meat)s?\b", "oak",
           ("add a box called back at 0, 0.18, 0, 1.4 m wide, 0.03 m deep, 1.75 m high, {0}", "add a box called left side at -0.73, 0, 0, 0.06 m wide, 0.4 m deep, 1.85 m high, {0}", "add a box called right side at 0.73, 0, 0, 0.06 m wide, 0.4 m deep, 1.85 m high, {0}",
            *(BOARD.replace("{1}", name).replace("{2}", at) for name, at in (("first", "0.08"), ("second", "0.55"), ("third", "1.02"), ("fourth", "1.7")))), "on the third board"),
    Recipe(r"(?:gold|coins?|treasures?)$", r"(?!)", "", ("add a hoard at 0, 0, 0, 1.9 m wide, 1.7 m deep, 0.7 m high", "make the hoard round")),
    Recipe(r"crown$", r"(?!)", "gold", ("add a crown, 0.4 m wide, 0.4 m deep, 0.24 m high, {0}",)),
    Recipe(r"\bbust(?: of .+)?$", r"(?!)", "stone", ("add a cylinder called foot, 0.34 m across, 0.1 m high, {0}", "add a bust at 0, 0, 0, {0}", "cut off the bottom 42% of the bust", "move the bust 0.36 m down"), "on top"))


PLAIN = {"sword": "nw_wswls001", "shield": "nw_ashlw001", "axe": "nw_waxbt001", "bow": "nw_wbwln001", "crossbow": "nw_wbwxl001", "staff": "nw_wdbqs001", "hammer": "nw_wblhw001", "skull": "dag_skullstat:head", "candle": "nw_plc_candle1", "skeleton": "tm_pl_skelhg1",
         "helmet": "nw_arhe001", "head": "", "bust": "x3_plc_statuec:head+neck+torso+left upper arm+right upper arm", "cup": "tm_pl_gbltgoldmt", "goblet": "tm_pl_gbltgoldmt",
         "lantern": "tm_pl_lantern03:body*tm_marble01+block+block2+block3+board+board2+blocks+panels+candle", "open book": "x0_tome", "bottle": "tm_pl_btlgreen", "wine bottle": "tm_pl_btlgreen", "potion": "tm_pl_btlclear", "flask": "tm_pl_btlclear", "vial": "tm_pl_btlclear", "phial": "tm_pl_btlclear", "hoard": "plc_treasurelrg:body>0.25"}  # which one is meant by a plain word; CODE:PIECE is one piece of it, CODE:PIECE+PIECE several, PIECE*PICTURE what of it has that picture, and >0.25 only what lies above so many meters. "": none, for the nearest is something else


HIGH = {"skull": 0.28, "bust": 1.07, "lantern": 0.55, "open book": 0.2, "potion": 0.3, "flask": 0.3, "vial": 0.22, "phial": 0.22}  # m, of what the game has in another size only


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


def thing_parts(code):
    """[glb.Part] of what is put on a sculpture as a whole. Where a hand holds it is at 0"""
    code, _, level = code.partition(">")
    code, _, piece = code.partition(":")
    like = like_of(code)
    parts = [part for part in modelbook.parts(like.models, tuple(bench.module_haks())) if not piece or {part.name, f"{part.name}*{part.material.name}".lower()} & {*piece.split("+")}] if like else []
    return [cut for part in parts if (cut := above(part, float(level)) if level else part).faces]


def above(part, level):
    """What of a part lies above so many meters"""
    faces = [face for face in part.faces if all(part.spots[i][2] > level for i in face)]
    used = {i: n for n, i in enumerate(sorted({i for face in faces for i in face}))}
    return part.like([part.spots[i] for i in used], [part.normals[i] for i in used], [part.laid[i] for i in used], [tuple(used[i] for i in face) for face in faces])


@functools.lru_cache(200)
def measured_thing(noun, haks):
    before, _, last = noun.rpartition(" ")
    if noun not in PLAIN and last in PLAIN and all(paintbox.only_color(w) or w == "glowing" or paintbox.materials_in(w) for w in before.split()):  # a green potion is a potion, and green is what it is painted
        return None
    if last == "statue" and before and (paintbox.only_color(before.split()[0]) or paintbox.materials_in(before.split()[0])):  # "bronze dragon statue" is asked for as "dragon statue", too
        return None
    code = PLAIN.get(noun) or (noun if "_" in noun else None)
    if code is None:
        near = [like for like in modelbook.closest(noun, bench.own_files(), haks, 8) if furniture.one_of(re.split(r",|\(| - | of ", like.name.lower())[0].split()[-1]) == furniture.one_of(noun.split()[-1])]
        if last == "statue" and before:  # one of a lion is no man on a pedestal
            near = [like for like in near if re.search(rf"\b{re.escape(before)}\b", like.name.lower())] or beasts(before)[:1]
        plain = [like for like in near if like.name.lower() == noun]
        code = (plain or near)[0].code if near else next((like.code for like in beasts(noun) if like.name.lower() == noun), "")  # a raven sits there as it is, and what is large is a statue of it
    try:
        spots = [p for part in thing_parts(code) for p in part.spots] if code else []
    except (ValueError, KeyError, IndexError):
        spots = []
    if not spots:
        return None
    size = [max(p[i] for p in spots) - min(p[i] for p in spots) for i in range(3)]
    if code.startswith("c_") and max(size) > 2.2 and last != "statue":
        return None
    return code, tuple(round(v * HIGH.get(noun, size[2]) / max(size[2], 1e-3), 3) for v in size)


words.THINGS.append(lambda noun: measured_thing(noun, tuple(bench.module_haks())))


def of_thing(text):
    """What is called so in the game or the module, each piece with its name, or None"""
    like = like_of(text)
    parts = Pieces(modelbook.parts(like.models, tuple(bench.module_haks()))) if like else None
    if parts and like.kind == "item" and (low := min(p[2] for part in parts for p in part.spots)):  # a hand holds it at 0, and here it lies on the ground
        for part in parts:
            part.spots = [(x, y, z - low) for x, y, z in part.spots]
    return parts or None


def without(line, names):
    """A step that speaks of a piece that isn't there, about what is -> (the step, the missing piece or ""). "On the lid" of a box without one is on top of it, and not on the ground inside it"""
    for word in PIECES if names else ():
        if any(furniture.one_of(w) == word for name in names for w in name.split()) or not (found := re.search(rf"(?i)\b(on top of|onto|upon|on|over|across|around|into|in|through) (?:the |its )(?:[a-z]+ )?{word}s?\b", line)):
            continue
        put = "around everything" if found[1].lower() == "around" else f"{'into' if found[1].lower() in ('into', 'in', 'through') else 'on'} the front of everything" if word == "door" else "on top of everything"
        return f"{line[:found.start()]}{put}{line[found.end():]}", word
    return line, ""


# ---- which one ---------------------------------------------------------------------------------------------------------------------
def beasts(wish):
    """[Like] of the creatures of the game that are nearest to a wish, for "Stone Wolf" and "statue of a wolf" """
    try:
        looks = skeletons.looks(hakbox.read_table("appearance", tuple(bench.module_haks()))[0])
    except (ValueError, KeyError, TypeError):
        return []
    out = {}
    for _, label, model in modelbook.creature(wish, looks):
        out.setdefault(model, modelbook.Like(label.replace("_", " "), model, "model", (model,)))
    return [*out.values()][:4]


def figure_in(title):
    """What a statue shows, or "": of "statue of a wolf" and "Marble Wolf Statue" the wolf"""
    low = title.lower()
    if m := re.search(rf"{STATUE} (?:of|with|showing) (?:an? |the |two )?([a-z ]+)", low):
        return m[1]
    found = re.search(STATUE, low)
    return re.sub(r"\b(?:an?|the|my|broken|old|small|large|big|ruined)\b", " ", low[:found.start()]).strip() if found else ""


def kinds_of(like):
    """{the kinds of furniture} that a thing of the game is, by its blueprint and its name"""
    return {*furniture.ROLES_OF.get(like.code, ()), meant.role_of(re.split(r",|\(| - ", like.name)[0])} - {""}


def such(like, title):
    """Whether a thing of the game is what the wish names, and doesn't only share a word with it: a rack for weapons is no wine rack, and "Bulwark of the Great Dragon" no dragon"""
    noun, name = furniture.one_of(modelbook.head_of(title).split()[-1]), re.split(r",|\(| - | of ", like.name.lower())[0].split() or [""]
    ends, theirs, role = furniture.one_of(name[-1]) == noun, kinds_of(like), meant.role_of(modelbook.head_of(title))
    if like.kind == "item":
        return ends
    if role and theirs:
        return role in theirs or any(one.split()[-1] == role.split()[-1] for one in theirs)
    return ends or furniture.one_of(name[-1]).endswith(noun) and len(noun) > 4 if role or not theirs else any(noun in one.split() and len(one.split()) == 1 for one in theirs) or ends and len(name) == 1


@functools.lru_cache(500)
def palette_has(noun):
    """Whether anything of the game is called so: there are racks, and no salons"""
    word = furniture.one_of(noun)
    return any(word in map(furniture.one_of, re.findall(r"[a-z]+", str(row["path"][-1]).lower())) for row in palette.rows("placeable", {}, ()))


def recipe_of(title, asked=""):
    """How it is built from plain shapes, if the game has nothing like it"""
    head = title.lower() if re.match(HEAP, title.lower()) else modelbook.head_of(title)
    if re.match(HEAP, head) and not re.search(RECIPES[1].words, head):
        return None
    return next((one for one in RECIPES if re.search(one.words, head) and not re.search(one.unless, f"{asked or title}".lower())), None)


def of_a_recipe(name):
    """Whether a piece is one of the plain shapes of which such a thing is built"""
    return any(re.search(rf"\b(?:called|a) {re.escape(re.sub(r'[0-9]+$', '', name))}\b", step) for one in RECIPES for step in one.steps)


def made_new(title, asked=""):
    """([the steps], where something without a place goes) for what the game has nothing like: from the plain shapes of its recipe, or a stack of one thing. ([], "") if nobody knows how"""
    if one := recipe_of(title, asked):
        look = next((name for *_, name in paintbox.materials_in(title.lower())), "") or paintbox.only_color(title.lower()) or one.of
        return [step.replace("{0}", look or "oak") for step in one.steps], one.put
    if not (heap := re.match(rf"(?i){HEAP}(.+)", title)):
        return [], ""
    m = re.match(rf"(?:({'|'.join(sorted(words.MANY, key=len, reverse=True))}|\d+) )?(.+)", re.split(r" (?:tied|with|on|in|and)\b", heap[1].lower())[0])
    many = min(5, int(m[1]) if (m[1] or "").isdigit() else words.MANY.get(m[1], 3))
    if not (likes := [like for like in nearest(words.singular(m[2])) if like.kind == "placeable"]):
        return [], ""
    look = next((name for *_, name in paintbox.materials_in(m[2])), "")
    look = "" if re.fullmatch(r"wood(?:en)?", look) else f", {look}"  # it has that already
    noun = words.singular(m[2]).split()[-1]
    return [f"add a {likes[0].code} called {noun}{look if look != ', ' else ''}" if not n else f"add a {likes[0].code} called {noun} on top of the {noun if n == 1 else f'{noun}{n}'}, turned {(11, -8, 14, -6)[n - 1]} degrees{look if look != ', ' else ''}" for n in range(many)], "on top"


def of_kind(like, kind):
    """Whether a thing of the game is of wood, stone or metal for the most part"""
    kinds = dress.told_apart(modelbook.parts(like.models, tuple(bench.module_haks())))[1]
    main = dress.main_of(kinds)[0]
    return bool(main) and kinds[main[0]].stuff == kind


def nearest(title, lines=()):
    """The things of the game that are nearest to a wish, first the one that has the pieces of which the steps speak: a statue with a head of its own, if that is to come off"""
    haks = tuple(bench.module_haks())
    if re.match(HEAP, title.lower()):  # a pile is what lies in it
        ready = like_of(meant.suited(title.lower().split()[-1]) or "-")
        return [ready] if ready and "pile" in f"{ready.name} {ready.code}".lower() else [like for like in modelbook.closest(title, bench.own_files(), haks, 8) if (noun := furniture.one_of(title.lower().split()[-1])) in [furniture.one_of(w) for w in re.findall(r"[a-z]+", like.name.lower())] and re.search(r"\bpiles?\b", like.name.lower())]
    if figure := figure_in(title):
        if re.search(WOMEN, figure) and (one := like_of("x2_plc_statue_f")):
            return [one]
        if some := beasts(figure):
            return some
    likes = modelbook.closest(title, bench.own_files(), haks, 8)
    if (said := paintbox.materials_in(modelbook.head_of(title))) and paintbox.stuff(said[-1][2]).kind == "wood" and not re.search(r"\bwood", title.lower()):  # the game says wooden, and never oak
        likes += [like for like in modelbook.closest(f"wooden {modelbook.head_of(title).split()[-1]}", bench.own_files(), haks, 8) if like not in likes]
    if other := next((other for word, other in SAME.items() if re.search(rf"\b{word}$", modelbook.head_of(title))), None):
        exact = [like for like in likes if furniture.one_of(like.name.lower()) == furniture.one_of(modelbook.head_of(title).split()[-1])]
        likes = [one, *(like for like in exact if like.code != one.code)] if "_" in other and (one := like_of(other)) else exact or modelbook.closest(other, bench.own_files(), haks, 8) or likes
    else:
        role = meant.role_of(modelbook.head_of(title))
        likes = [like for like in likes if such(like, title)] or [one for one in [role and like_of(meant.suited(modelbook.head_of(title)))] if one]
    if re.search(BROKEN, title.lower()):  # the game has a ruined wagon, too
        likes = sorted(likes, key=lambda like: not re.search(BROKEN, like.name.lower()))
    if figure:  # a king is no woman with a sword, and what it is of is painted from head to foot
        likes = sorted(likes, key=lambda like: like.code in FIGURES)
    elif len(likes) > 1 and (said := paintbox.materials_in(modelbook.head_of(title))):  # of two braziers the one of iron is begun with, if it shall be of iron
        likes = sorted(likes, key=lambda like: not of_kind(like, paintbox.stuff(said[-1][2]).kind))
    likes = sorted(likes, key=lambda like: any(re.search(codes, like.code) and not re.search(meant_, title.lower()) for codes, meant_ in ODD))
    said = " ".join(lines).lower()
    has = lambda like: sum(bool(re.search(rf"\b{re.escape(piece[0])}\b", said)) for piece in modelbook.whole(like.models, haks)["pieces"] if piece[0] != "body")
    return sorted(likes, key=lambda like: -has(like)) or (beasts(title) if beasts(modelbook.head_of(title).split()[-1]) else [])  # a knight's tomb is no knight


# ---- from steps that build to steps that change ----------------------------------------------------------------------------------------
def builds(lines):
    """Whether the first step stands something new on empty ground. If not, the steps are about something that is there, and that has to come from somewhere"""
    if not lines:
        return False
    try:
        step, _ = words.understood(lines[0], [])
    except ValueError:
        return False
    return step["do"] == "add" and not step.get("to") and (step["name"] == "body" or bool(re.search(r"\d", lines[0]))) and not re.search(r"\b(?:on|onto|into|in|to|around|over|across|through) (?:the|its|top)\b", lines[0].lower())


def all_painted(lines):
    return any(re.match(r"(?:paint|colou?r|cover|make) (?:everything|all|it|the whole)\b", line.lower()) and not re.search(r"\d", line) for line in lines)


def made_of(title, lines):
    """The step that gives what was begun with the material of the wish: "Black Iron Chest" is of black iron, if no step paints all of it"""
    if all_painted(lines):
        return []
    said = paintbox.materials_in(" ".join(modelbook.head_of(title).split()[:-1]))
    look = said[-1][2] if said else color if (color := paintbox.only_color(" ".join(modelbook.head_of(title).split()[:-1]))) else "grey stone" if figure_in(title) and beasts(figure_in(title)) else ""
    return [f"paint everything {look}"] if look else []


def spoken(line, names, own):
    """A step of a body that was built, about the original: its names for that body become the piece of the original that is meant"""
    called = rf"(?:the |its |my )*\b(?:{'|'.join(sorted(map(re.escape, names), key=len, reverse=True))})\b"
    body = "body" if "body" in own else "everything"
    line = re.sub(rf"(?i)\b(on top of|onto|upon|on|over|across) {called}(?!['\w])", lambda m: f"{m[1]} the lid" if "lid" in own else f"{m[1]} everything", line)
    line = re.sub(rf"(?i)\b((?:tip|end|bend|curve|arch|hook|arm) of|(?:hanging|hangs|hung) (?:from|on)) {called}(?!['\w])", lambda m: f"{m[1]} everything", line)
    if re.match(r"(?i)(?:bend|curve|twist|taper|swell|turn|tilt|lean|move|paint|make|scale|resize|stretch)\b", line):
        body = "everything"
    return re.sub(rf"(?i){called}(?!['\w])", "everything" if body == "everything" else "the body", line)


def taken_over(title, lines, like):
    """The steps that build a body, as steps that change the original -> (the steps, [what became of the others]). Size and material of the body stay, and so does all that is no part of a plain one"""
    haks = tuple(bench.module_haks())
    row = modelbook.whole(like.models, haks)
    own, nouns = [piece[0] for piece in row["pieces"]], {furniture.one_of(w) for w in re.findall(r"[a-z]+", title.lower())}
    names, built, wide, high, out, left, look, apart = {"body"}, [], [0.0, 0.0], 0.0, [], [], "", set()
    theirs = {}  # {what a step calls it: the piece of the original that it is}
    for n, line in enumerate(lines):
        for said, piece in theirs.items():
            line = re.sub(rf"(?i)\b(?:the|its|my) {re.escape(said)}(?!['\w])", f"the {piece}", line)
        now = spoken(line, names, own) if n else line
        try:
            step, _ = words.understood(now, [*own, *built])
        except ValueError:
            out.append(now)
            continue
        name = re.sub(r"\d+$", "", step.get("name") or "")
        noun = furniture.one_of(name.split()[-1]) if name else ""
        has = next((piece for piece in own if n and noun and piece != "body" and furniture.one_of(piece) in (noun, *ALSO.get(noun, ()))), None)
        if step["do"] == "add" and (not n or step["shape"] in SIMPLE and (has or noun in FRAME | nouns)):
            size = [v or 0 for v in step["size"]]
            if not has:
                wide, high = [max(a, b) for a, b in zip(wide, size)], high + size[2] * (not n or step.get("rel") == "top")
            if has:
                apart.add(has)
                out += [f"paint the {has} {step['look']}"] if step["look"] else []
            elif not n:
                look = step["look"]
            if n:
                left.append(name)
            if has and name not in own:
                theirs[name] = has
            names |= {name} - ({*own, *theirs} if n else set())  # the first is the body, also when the original calls something small so
        elif step["do"] in SMOOTHED:
            left.append(step["do"])
        else:
            if step["do"] == "add":
                built.append(step["name"])
            out.append(now)
    paint = [] if all_painted(out) else [f"paint everything {look}"] if look else made_of(title, out)
    said = [*wide, high]
    plain = [piece for piece in row["pieces"] if piece[0] not in apart] or row["pieces"]  # an oven is no smaller for the chimney of the original
    size = [max(max(p[3][i] for p in plain) - min(p[2][i] for p in plain), 0.01) for i in range(3)]
    side = max(range(3), key=lambda i: said[i])
    shares = [a / b for a, b in zip(said, size)]
    much = (sorted(shares)[1] if max(said) < 2.5 * min(said) else shares[side]) if re.search(r"\d", lines[0]) else 1.0  # a post is as long as said. Of what is about as high as wide the middle one counts
    whole = re.search(r"\b(?:called|named) (?:the )?body\b", lines[0], re.I) or any(furniture.one_of(w) in nouns for w in re.findall(r"[a-z]+", lines[0].lower()))
    sized = [f"make everything {much:.2f} times larger"] if abs(much - 1) > 0.1 and (whole or 0.5 < much < 2) else []
    did = ", ".join(filter(None, [f"it is of {look}" if look else "", f"it is {much:.2f} times as large as in the game" if sized else ""]))
    said = [f"Your body became that one: {did}." if did else "Your body became that one."]
    if left:
        said.append(f"Left out, for the original has its own: {', '.join(dict.fromkeys(left))}. What is missed can be added with a new step.")
    return [*paint, *sized, *out], said


def shaped(title, lines):
    """"Round Brick Oven": round is a wish, too, and a small model often leaves it in the name -> (the steps with what is missing, [what to say])"""
    said, first, last, low = " ".join(lines).lower(), [], [], title.lower()
    if re.search(r"\b(?:broken|wrecked|shattered|ruined)\b.*\b(?:boat|rowboat|barrel|cart|wagon|crate)$", low) and not re.search(SHAPES[-1][1], said):  # thin boards have no room for a crack
        return [*lines, "break a hole into everything"], ["The name says so: it is broken."]
    for word, done, line, early in SHAPES:
        if (found := re.search(word, low)) and not re.search(done, said) and line not in last:
            (first if early else last).append(line)
            said += f" {line}"
    paint = next((n for n, line in enumerate(lines) if not re.match(r"(?:paint|make everything [\d.]+ times)", line)), len(lines))
    return [*lines[:paint], *first, *lines[paint:], *last], [f"The name says so: {'; '.join([*first, *last])}."] if first or last else []


def begun_with(title, lines, own=None):
    """-> (what a sculpture begins with that nobody named, the steps, [what to say]): the nearest thing of the game with the material of the wish, or "" if the game has nothing like it. own: the thing that somebody chose"""
    likes = [own] if own else nearest(title, lines)
    if not likes:
        return "", lines, []
    haks, best, more = tuple(bench.module_haks()), likes[0], []
    if builds(lines):
        lines, more = taken_over(title, lines, best)
    else:
        lines = [*made_of(title, lines), *lines]
    lines, formed = shaped(re.sub(BROKEN, " ", title.lower()) if re.search(BROKEN, best.name.lower()) else title, lines)
    more += formed
    row, tall = modelbook.whole(best.models, haks), []
    if "lid" in [piece[0] for piece in row["pieces"]] and not any(re.search(r"\bopens?\b", line.lower()) for line in lines):
        lines = [*lines, "the lid opens at the back"]
    others = [f"{like.name} ({like.code})" for like in likes[1:4]]
    for name, many, low, high, *_ in row["pieces"] if re.search(r"\b(?:cart|wagon|carriage|chariot|coach)s?\b", title.lower()) else ():
        if name.startswith("post") and many == 2 and name not in " ".join(lines).lower() and high[2] > row["low"] + row["size"][2] - 0.1:
            tall.append(f"Its two shafts ({name}) stand upright, {high[2] - low[2]:.1f} m high, as in the original. To lay them down: \"tilt the {name} 80 degrees to the front\".")
    return best.code, lines, [*more, *tall] if own else [f"Begun with {best.name} of the game ({best.code}), the nearest to it, as a start: change of it what the wish wants otherwise."
                              + (f" Also near: {', '.join(others)}: begin=\"{likes[1].code}\" takes that one." if others else "") + ' begin="from scratch" builds it from the ground up.', *more, *tall]


def ready(title, todo):
    """The sentence with which make_thing makes the same without Blender, or "": a plain thing, also with a lattice or a twist, needs no sculpture"""
    more = []
    for step in todo:
        if step["do"] == "add" and step["shape"] in ("lattice", "grid") and not step.get("many"):
            more.append(f"with {'an x lattice' if step['shape'] == 'lattice' else 'a grid'}" + (f" of {step['look']}" if step["look"] else ""))
        elif step["do"] == "twist":
            more.append("twisted")
        elif not (step["do"] == "hinge" or step["do"] == "paint" and step["piece"] == "all"):
            return ""
    sentence = " ".join([re.sub(r"^(?:an?|the|my) ", "", title.lower()), *more])
    try:
        made = maker.understood(sentence)
    except ValueError:
        return ""
    return "" if made.unused or not made.main or len(made.patterns) < len(more) else sentence


LEAST = 0.25  # so much of its outline has whatever still is such a thing, also a bent lamp post. A slab has less than 0.2 beside any thing of the game


def alike(title, parts, own=""):
    """(the thing of the game it is compared with, how much their outlines have in common, how many times as large it is) or None. own: what it was begun with"""
    like = own and like_of(own) or next(iter(nearest(title)), None)
    others = modelbook.parts(like.models, tuple(bench.module_haks())) if like else None
    return (like, *modelbook.likeness(parts, others)) if others else None


def compared(title, pieces):
    """What is odd about its size beside such things of the game, as a question, or "": the wish decides"""
    if not (likes := nearest(title)):
        return ""
    long = max(max(p["high"][i] for p in pieces) - min(p["low"][i] for p in pieces) for i in range(3))
    haks = tuple(bench.module_haks())
    usual = modelbook.usual(likes[0], bench.own_files(), haks) if likes[0].kind != "model" else None
    least, most = usual[0] if usual else [max(modelbook.whole(likes[0].models, haks)["size"])] * 2
    if 0.6 * least <= long <= 1.6 * most:
        return ""
    noun = modelbook.head_of(title).split()[-1]
    return f"Its longest side is {long:.2f} m, and that of a {noun} in the game {f'{least:.1f} to {most:.1f}' if most - least > 0.1 else f'about {most:.1f}'} m. If that isn't meant: \"make everything {(least if long < least else most) / long:.1f} times larger\"."
