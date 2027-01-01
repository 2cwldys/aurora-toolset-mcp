"""A whole new tileset from one sentence: "a snowy dwarven town with walls of blue ice, a road of dark cobbles, cottages of gray stone with slate roofs, and cliffs". What is said of the ground, the walls, the roads and
the buildings is taken as it was said. What isn't said follows from the kind of land. Each surface is a picture of the game, chosen by eye and dyed if another color is wanted, so a new tileset looks as if it
belonged to the game. -> a design for the tile maker, its files, and what was understood and what was not."""
import json
import math
import re
import textwrap
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageColor, ImageStat

import allowed
import colors
import demands
import fronts
import gamepictures
import glb
import maker
import masonry
import ownlooks
import strewn
import surfaces
import tilesets

NEAR = 0.05  # so far apart two colors look the same, see colors.lab
LIKE = 0.12  # and so far one of several pictures may be from a wish to be the one that is dyed. Further away the first one is, for it was chosen as the best of them
# What people mean by the color of something that nobody painted: red sand is the orange of rust, and a yellow meadow is dry
NATURE = {"red": "#b4562c", "yellow": "#b89a48", "green": "#4c7030", "orange": "#c0743a", "brown": "#6a4a2e", "blue": "#5a7ca8", "gold": "#c89c48", "golden": "#c89c48"}
MOST = {"crossers": 3, "terrains": 2, "features": 12}
# And green marble is no lawn
STONES = {"red": "#94443a", "yellow": "#c0a468", "green": "#44705a", "orange": "#b87850", "brown": "#6a5240", "blue": "#4c6690", "gold": "#c89c48", "golden": "#c89c48", "pink": "#c89a94", "purple": "#5e4a70", "violet": "#5e4a70"}


class Made(NamedTuple):
    """What something can be made of. step: how it sounds to walk on it; pictures: of the game, the best one first"""
    words: str
    step: str
    pictures: tuple


def made(words, step, *pictures):
    return Made(words, step, pictures)


# What says more stands before what says less: "cracked mud" before "mud". All of these were looked at; those for the ground look the same after a quarter turn
GROUNDS = (
    made(r"(?:melting|dirty|old|trampled) snow|slush|snow and (?:earth|dirt|mud)", "Snow", "tts01_dirt03", "tts02_dirt03"),
    made(r"snow(?:y|fields?)?|frost", "Snow", "tts01_grass02", "trs02_grass01"),
    made(r"ice|icy|glaciers?", "Stone", "tti01_icefloor"),
    made(r"(?:cracked|dried|dry|parched) (?:mud|earth|clay|ground)|salt flats?", "Dirt", "ttd01_driedmud01"),
    made(r"sand(?:y)?|dunes?", "Sand", "tcn01_sand", "plc_sand01", "trm02_sand01"),
    made(r"lava|magma|embers?", "Stone", "tdm01_lava01"),
    made(r"ash(?:es|en)?|soot|coal|black (?:earth|soil|dirt)|burnt (?:earth|soil|ground)|scorched (?:earth|soil|ground)", "Dirt", "pdag_hcob2"),
    made(r"mud(?:dy)?|bog|marsh|swamp|peat", "Mud", "tcm02_dirt03", "tno01_dirt01"),
    made(r"(?:lush|fresh|bright|tropical) (?:green )?(?:grass|lawn|meadow)|lawns?", "Grass", "ttz01_grass02"),
    made(r"forest floor|fallen leaves|moss(?:y)?(?! (?:stone|rock|slab|cobble|brick|flag))", "Leaves", "ttf01_grass01", "ttf02_grass01"),
    made(r"grass(?:y|land)?|meadows?|turf|pastures?", "Grass", "ttr01_grass02", "trm02_grass01", "ttz01_grass02"),
    made(r"gravel|pebbles?", "Dirt", "ttu01_florrck", "tcm02_gravel", "ttf01_gravel01"),
    made(r"cobble(?:s|d|stones?)?", "Stone", "tcn01_cobb03", "tcn01_cobb02"),
    made(r"marble", "Stone", "trm02_flrslabs02", "tde01_wall9p"),
    made(r"obsidian|volcanic (?:rock|glass|stone)|basalt|black rock|lava rock", "Stone", "tib_ground"),
    made(r"tiles?|tiled", "Stone", "tni02_floor04", "tsw01_floor01", "tts01_flgstn01"),
    made(r"wood(?:en)?|timber|parquet|boards?|planks?|oak", "Wood", "tni01_dirt"),
    made(r"carpets?|rugs?|cloth|velvet", "Carpet", "plc_fabric3", "plc_fabric1", "plc_fabric2", "plc_fabric"),
    made(r"metal|iron|steel|copper|brass|bronze", "Metal", "tsw01_metal04"),
    made(r"crystals?|amethyst|coral", "Stone", "tdt01_rock03"),
    made(r"rock(?:y|s)?|bare stone|cave floor|granite", "Stone", "tib_ground", "ttu01_rock3"),
    made(r"stones?|slabs?|flag ?stones?|paving|paved|pavement|bricks?|sandstone", "Stone", "tds01_floor01", "tno01_flrslabs06", "tin01_stone05"),
    made(r"dirt|earth(?:en)?|soil|clay|loam|dust(?:y)?", "Dirt", "tcn01_dir01t", "tno01_dirt01"),
)
WALLS = (
    made(r"ice|icy|glaciers?", "", "tti01_iceclear"),
    made(r"snow(?:y|-covered| covered)?(?: rocks?| stones?| cliffs?)?", "", "trs02_rock02"),
    made(r"(?:red|canyon) (?:rocks?|cliffs?)|canyons?", "", "ttd01_cliff02"),
    made(r"obsidian|basalt|volcanic (?:rock|glass|stone)|lava rock", "", "tib_ground"),
    made(r"marble", "", "tcn01_marbl01", "tde01_wall9p"),
    made(r"sandstone", "", "tcm02_marbl01"),
    made(r"adobe|mud ?bricks?|clay|loam", "", "ttd01_adobe01"),
    made(r"bricks?", "", "tts02_brick01", "tts01_brick01", "tcn01_brick03"),
    made(r"plaster(?:ed)?|stucco|half-?timber(?:ed)?|whitewash(?:ed)?|daub", "", "tcm02_wall02", "tcm02_plaster02", "tcn01_plstr00"),
    made(r"logs?|planks?|boards?|wood(?:en)?|timber|oak|pine|beams?", "", "tno01_planks02", "tcm02_planks03", "tno01_wood02"),
    made(r"rivet(?:s|ed)|iron|steel|metal|copper|brass|bronze", "", "tin01__metal01", "tsw01_metal01"),
    made(r"bones?|ivory", "", "tdt01_bone01"),
    made(r"crystals?|amethyst|coral", "", "tdt01_rock03"),
    made(r"cloth|canvas|hides?|leather|felt", "", "plc_fabric"),
    made(r"reeds?|straw|thatch(?:ed)?|wicker", "", "tno01_thatch5"),
    made(r"moss(?:y)?(?: (?:stones?|rocks?|walls?|blocks?))?", "", "tcm02_stone052", "ttf02_cliff02"),
    made(r"rocks?|rocky|cliffs?|cave(?:rn)?s?|granite|boulders?", "", "ttu01_rock01", "tdm01_rock03", "ttu01_rock3", "ttf01_rock02"),
    made(r"earth|dirt|sod|turf", "", "tno01_wtcliff03"),
    made(r"(?:large |great |heavy |cut )?(?:blocks?|slabs?)", "", "tcm02_marbl01", "tde01_wall9h"),
    made(r"stones?|field ?stones?|rubble|masonry", "", "tcm02_wall03", "tcm02_wall01", "twc03_wall03", "tno01_stone12"),
)
ROOFS = (
    made(r"snow(?:y|-covered| covered)?", "", "tts02_thatch05", "tts01_roof02"),
    made(r"thatch(?:ed)?|straw|reeds?|palm leaves", "", "tno01_thatch5", "trm02_thatch01"),
    made(r"slates?|stones?", "", "tno01_roof7"),
    made(r"copper|verdigris|metal", "", "tcm02_roof01"),
    made(r"(?:clay |roof )?tiles?|tiled|terracotta", "", "ttd01_rcroof"),
    made(r"shingles?|shingled|wood(?:en)?|planks?|boards?", "", "tcm02_roof04", "trm02_roof02", "tcm02_roof03"),
    made(r"cloth|canvas|hides?|leather|felt|sailcloth", "", "plc_fabric"),
    made(r"turf|grass|moss(?:y)?|sod", "", "ttf02_grass01", "trm02_elfroof01"),
    made(r"ice|icy", "", "tti01_icefloor"),
)
BEAMS = {"dark": "tcm02_wood03", "light": "tno01_wood02", "gray": "tcm02_planks04"}


class Land(NamedTuple):
    """What a kind of land is like where nothing is said"""
    words: str
    inside: bool
    ground: str
    wall: str
    road: str
    house: str
    roof: str
    beam: str = "dark"
    life: tuple = ()  # what grows or lies there, in words for make_thing


LANDS = (
    Land(r"sewers?|cisterns?|canals?", True, "dark slabs", "mossy stone", "gravel", "stone", "slate"),
    Land(r"dungeons?|prisons?|jails?|crypts?|tombs?|catacombs?|mausoleums?|vaults?|torture", True, "dark tiles", "dark stone", "gravel", "stone", "slate"),
    Land(r"palaces?|throne rooms?|castle (?:halls?|interiors?)|ball ?rooms?|cathedral interiors?", True, "marble", "marble", "red carpet", "marble", "copper", life=("white pillars",)),
    Land(r"starships?|space ?(?:ships?|stations?)|machine|factory|steam ?works|clockwork", True, "metal", "iron", "gravel", "iron", "metal"),
    Land(r"ship(?:'s)? (?:deck|interior)|below deck|taverns? interior|log halls?|timber halls?|mead halls? interior", True, "parquet", "planks", "carpet", "planks", "shingles"),
    Land(r"ice caves?|frozen caves?|ice caverns?", True, "ice", "blue ice", "snow", "ice", "ice", life=("blue crystals",)),
    Land(r"lava caves?|volcanic caves?|infernal halls?", True, "obsidian", "obsidian", "lava", "obsidian", "slate", life=("stalagmites",)),
    Land(r"caves?|caverns?|mines?|mine shafts?|underdark|drow|grottos?|lairs?|tunnels?|warrens?", True, "gravel", "rock", "dirt", "stone", "slate", life=("stalagmites", "mushrooms")),
    Land(r"snow(?:y|ed|bound)?|winter(?:y|ly)?|wintry|frozen|arctic|polar|ic[ey]|frost(?:y|bitten)?|tundra|glaci\w+", False, "snow", "snowy rock", "trampled snow", "dark stone", "snow covered", life=("fir trees", "boulders")),
    Land(r"oas[ie]s", False, "sand", "red rock", "dried mud", "adobe", "flat", "light", life=("palm trees", "sandstone boulders")),
    Land(r"deserts?|dunes?|arid|sandy|sand|sands", False, "sand", "red rock", "dried mud", "adobe", "flat", "light", life=("cacti", "sandstone boulders", "dead trees")),
    Land(r"canyons?|badlands?|savannahs?|steppes?|prairies?", False, "dried mud", "red rock", "dirt", "adobe", "flat", "light", life=("tall grass", "sandstone boulders", "dead trees")),
    Land(r"volcan\w+|lava|hell(?:ish)?|infernal|abyss(?:al)?|ash(?:en|y|es)?|burnt|scorched|nine hells", False, "ash", "obsidian", "gravel", "obsidian", "slate", life=("burnt trees", "black boulders")),
    Land(r"swamps?|swampy|bogs?|marsh(?:es|y|lands?)?|moors?|fens?|mires?", False, "mud", "mossy rock", "gravel", "planks", "reed", life=("willow trees", "reeds", "dead trees")),
    Land(r"jungles?|tropic(?:al|s)?|islands?|beach(?:es)?|coral|lagoons?", False, "lush grass", "rock", "sand", "planks", "palm leaves", "light", life=("palm trees", "ferns", "boulders")),
    Land(r"undead|cursed|haunted|blight(?:ed)?|dead|grave ?yards?|cemeter(?:y|ies)|necropolis|shadow\w*", False, "ash", "dark stone", "gravel", "dark stone", "slate", "gray", life=("dead trees", "gravestones")),
    Land(r"alien|crystal(?:line)?|astral|otherworldly|dream\w*", False, "crystal", "crystal", "marble", "crystal", "copper", life=("purple crystals", "giant mushrooms")),
    Land(r"forests?|woods?|woodlands?|groves?|fey|elven|elvish|druid\w*|glades?", False, "forest floor", "mossy rock", "dirt", "planks", "shingles", life=("trees", "ferns", "tree stumps", "boulders")),
    Land(r"mountains?|highlands?|alpine|hills?|hilly|dwar(?:f|ven|ves)|peaks?", False, "grass", "rock", "gravel", "stone", "slate", life=("fir trees", "boulders")),
    Land(r"cit(?:y|ies)|metropolis|harbou?rs?|ports?|castles?|citadels?|fortress(?:es)?|ruins?|ruined", False, "slabs", "stone", "cobbles", "plaster", "tiles", life=("trees",)),
    Land(r"", False, "grass", "stone", "dirt", "plaster", "shingles", life=("trees", "bushes", "boulders")),
)
INSIDE = re.compile(r"\b(?:interiors?|inside|indoors?|underground|corridors?|rooms?|halls?(?! of fame))\b", re.I)
OUTSIDE = re.compile(r"\b(?:outside|outdoors?|open[- ]air|landscapes?|countryside|exteriors?|villages?|towns?|cit(?:y|ies)|wilderness|under the (?:open )?sky)\b", re.I)
# Places that have buildings although nobody names one
LIVED = ((r"villages?|hamlets?|settlements?|farm ?lands?|farms?|farmsteads?", ("House", "Barn", "Well")), (r"towns?|cit(?:y|ies)|harbou?rs?|ports?", ("House", "Inn", "Tower", "Well")),
         (r"ruins|ruined (?:cit(?:y|ies)|towns?|temples?)|lost cit(?:y|ies)", ("Ruin", "Columns")), (r"camps?|encampments?", ("Tent",)))

ROADS = re.compile(r"\b(?:(?P<wide>wide|broad|narrow|small) )?(?P<made>(?:[\w-]+ ){0,3}?)(?P<what>roads?|streets?|paths?|trails?|tracks?|lanes?|walkways?|footpaths?)\b", re.I)
# The game's own pictures of them move by themselves. What has another color gets a picture of its own, and the tile maker says how it moves
LIQUIDS = ((r"lava|magma|molten (?:rock|stone|metal)|fire", "Lava", "tdm01_lava01"), (r"blood", "Blood", "#5a0c0c"), (r"slime|ooze|goo", "Slime", "#4c8a22"), (r"acid|poison", "Acid", "#7ea01c"),
           (r"oil|tar|pitch|ink", "Oil", "#15130f"), (r"mercury|quicksilver", "Mercury", "#a8aeb4"), (r"sewage|swamp water|dirty water|murky water|muddy water|bog water", "Water", "tcm02_water01"))
# What water looks like where nobody says it: (the land, its picture)
WATERS = ((r"sewers?|cisterns?|swamps?|swampy|bogs?|marsh\w*|fens?|mires?|moors?", "tcm02_water01"), (r"oas[ie]s|jungles?|tropic\w*|islands?|beach\w*|coral|lagoons?|seas?|oceans?|coast\w*", "ttz01_water01"),
          (r"snow\w*|winter\w*|wintry|arctic|polar|ic[ey]|frost\w*|tundra", "tts01_water01"), (r"undead|cursed|haunted|shadow\w*|caves?|caverns?|mines?|underdark|drow|dungeons?|crypts?", "ttf01_water01"), (r"", "ttr01_water01"))
# Places that have water although nobody names it
SHORES = re.compile(r"\b(?:harbou?rs?|ports?|docks?|oas[ie]s|coasts?|coastal|beach(?:es)?|islands?|lagoons?|swamps?|marsh(?:es|lands?)?|sewers?|river ?sides?|lake ?sides?|fishing villages?)\b", re.I)
FROZEN = re.compile(r"\b(?:frozen|ice-covered|iced|icy)\b", re.I)  # one walks on it
BANK = re.compile(r"\b(?:river ?)?(?:banks?|shores?|shorelines?)\b(?! of (?:the|a)\b)", re.I)
BRIDGE = re.compile(r"\b(?:foot)?bridges?\b", re.I)
GREENS = re.compile(r"\b(?P<what>plazas?|squares?|market ?places?|courtyards?|patch(?:es)?|fields?|clearings?|lawns?|terraces?)\b", re.I)
GRAIN = re.compile(r"\b(?:wheat|barley|rye|grain|corn)[ -]?fields?\b|\bfields? (?:of|with|full of) (?:\w+ )?(?:wheat|barley|rye|grain|corn)\b", re.I)
HEIGHTS = re.compile(r"\b(?:cliffs?|heights|hills?|hilly|stairs|steep|plateaus?|raised ground|different levels|several levels|ledges?)\b", re.I)
WALL = re.compile(r"\b(?:walls?|walled|cliffs?|rock faces?)\b", re.I)
FLOOR = re.compile(r"\b(?:floors?|ground|soil|covered (?:in|with)|floored)\b", re.I)
ROOF = re.compile(r"\b(?:roofs?|roofed|roofing)\b", re.I)
BEAM = re.compile(r"\b(?:beams?|timber frames?|framing|window frames?|posts)\b", re.I)
GLOW = re.compile(r"\b(?:glow\w*|shining|luminous|neon)\b[\w ]{0,30}\b(?:strips?|lines?|seams?|runes?|veins?|bands?|glyphs?)\b|\b(?:strips?|lines?|seams?|runes?|veins?|bands?|glyphs?)\b[\w ]{0,20}\bglow\w*", re.I)
ITS = r"(?:lava|magma|molten (?:rock|stone|metal)|fire|blood|slime|ooze|goo|acid|poison|oil|tar|pitch|ink|mercury|quicksilver|sewage)"
POOL = r"(?:rivers?|lakes?|ponds?|pools?|streams?|brooks?|creeks?|seas?|oceans?|moats?|canals?|channels?)"
WATER = re.compile(rf"\b(?:(?:{POOL}|water) of (?:[\w-]+ )?{ITS}|{ITS}[- ]{POOL}|{POOL}|water)\b", re.I)
FALLS = re.compile(r"\b(?:water|lava)[- ]?falls?\b|\bfountains?\b", re.I)
# "a village by a clear lake": where it stands goes with it
BESIDE = re.compile(rf"\s*\b(?:(?:at|by|on|along|near|beside|around|next to|in front of|in the middle of|surrounded by|full of|across)\s+)?(?:the (?:bank|shore|edge|side)s? of\s+)?(?:(?:an?|the|some|two|three|many|several)\s+)?"
                    rf"(?P<made>(?:(?!(?:at|by|on|of|along|near|in|an?|the|and|with)\b)[\w-]+\s+){{0,3}}?)(?P<what>{WATER.pattern})", re.I)
HIGH = re.compile(r"\b(\d+(?:[.,]\d+)?) ?(?:m|meters?|metres?)[- ](?:high|tall)\b|\b(?:very )?(?P<word>high|tall|low)(?= (?:[\w-]+ ){0,2}walls?\b)", re.I)
FILE = re.compile(r"[\w ()-]*[\w()-]\.(?:png|jpe?g|webp|bmp|tga)\b", re.I)
NAMED = re.compile(r"""\b(?:called|named)\s+(?:"([^"]{1,40})"|'([^']{1,40})'|((?:[A-Z][\w'-]*)(?: (?:of|the|and|[A-Z][\w'-]*))*))""")
SAID = re.compile(r"^\s*(?:please\s+)?(?:(?:can|could) you\s+)?(?:make|create|build|design|generate|give)?\s*(?:me|us)?\s*(?:an?|the|my)?\s*(?:(?:whole|new|own|custom|complete)\s+)*tile ?sets?\s*(?:of|for|from|with|that (?:is|shows)|:|,)?\s*", re.I)
PLANTS = re.compile(r"\b(?:(?!of\b|and\b|with\b|the\b|an?\b)[\w-]+ ){0,2}(?:trees?|firs?|birch(?:es)?|willows?|mushrooms?|crystals?|boulders?|stalagmites?|stumps?|grave ?stones?|tomb ?stones?|hedges?|statues?|palms?(?! lea)|cact(?:us|uses|i)|bush(?:es)?|shrubs?|ferns?|cattails|bamboo|flowers|tall grass|wheat(?! fields?))\b", re.I)
GROUP, FULL = 3, 5000  # so many of them stand together on a tile, unless they have more triangles than this
# How somebody asks for a tileset that isn't there yet. Whoever wants Rural with other grass asks for a change, see tilemix.py
ASKED = r"\b(?:new|whole|complete|custom)\s+(?:[\w-]+\s+){0,2}tile ?sets?\b|\b(?:make|create|build|design|generate)\s+(?:me\s+|us\s+)?(?:an?|my)\s+(?:[\w-]+\s+){0,2}tile ?sets?\b|\btile ?sets? of (?:my|our|its|their) own\b"
AREA = re.compile(r"[,.;]?\s*\b(?:(?:and|then|also|with)\s+)*(?:(?:make|build|create|add|put|give me)\s+)?(?:me\s+)?(?:an?|one|two|three|some)\s+(?:(?!tile)[\w-]+\s+){0,3}?(?:areas?|maps?)\b.*", re.I | re.S)  # what comes after the tileset, and is none of it
PARTS = re.compile(r"(\s*[,;:]\s*(?:and\s+|with\s+)?|\.\s+|\s+(?:with|and|but|plus)\s+)", re.I)
FILLS = re.compile(r"\b(?:an?|the|of|in|on|made|from|out|some|few|several|many|lots?|is|are|has|have|it|its|their|there|that|which|whose|all|around|between|along|over|by|to|with|and|at|for|as|like|old|new|small|large|big|little|"
                   r"huge|great|simple|plain|worn|ancient|covered|paved|built|one|two|three|four|five|six|style|look\w*|land\w*|place|area|region|world|tile ?set|open|air|winding|long|dwar(?:f|ven|ves)|elven|elvish|human|orcish|"
                   r"medieval|fantasy|kind|sort|houses?|building\w*|high|tall|low|wide|narrow|broad|round|pointed|stepped)\b", re.I)


def found(table, words):
    """(what the words say it is made of, the words that said it), the one that stands first in them. None if they say nothing"""
    hits = [(hit.start(), n, row, hit) for n, row in enumerate(table) if (hit := re.search(rf"\b(?:{row.words})\b", words, re.I))]
    return min(hits, key=lambda h: (h[0], h[1]))[2:] if hits else None


# How much of a color something takes that grew or froze by itself. Blue ice is ice with a tint and no blue paint, and what people dye or paint takes most of it
TAKES = ((r"ice|icy|glaciers?|snow\w*|frost", 0.3), (r"sand\w*|dunes?|grass\w*|meadows?|lawns?|turf|earth|dirt|mud|soil|ash\w*|rocks?|cliffs?|gravel|moss\w*", 0.55), (r"stones?|slabs?|cobble\w*|blocks?|bricks?|sandstone|marble|slates?|tiles?|wood\w*|planks?|shingles?|copper|verdigris|bronze|brass|iron|steel", 0.65))


def dyed(page, wanted, much=0.8):
    """A picture in another color. Its light and its shadows stay, and the rest of its own color"""
    have = ImageStat.Stat(page.convert("RGB")).mean
    want = [much * w + (1 - much) * h for w, h in zip(wanted, have)]
    gray, middle = page.convert("L"), max(8.0, 0.3 * have[0] + 0.59 * have[1] + 0.11 * have[2])
    # of its light the half, so a black floor is not one flat spot and a white one doesn't burn out
    return Image.merge("RGB", [gray.point(lambda v, w=w: max(0, min(255, round(w * (v / middle) ** 0.8)))) for w in want])


def color_of(words, material=""):
    """The color that is said, without that of the material's own name: "slate" is a stone, "slate blue" a color"""
    rest = re.sub(rf"\b{re.escape(material)}\b", " ", words, flags=re.I) if material else words
    return colors.meant(rest.lower())


def shade_of(words):
    return -1 if re.search(r"\b(?:dark|darker|gloomy|blackened|sooty)\b", words, re.I) else 1 if re.search(r"\b(?:light|pale|bright)\b", words, re.I) else 0


class Surface(NamedTuple):
    picture: Image.Image
    said: str       # "gray cobbles: tcn01_cobb03"
    step: str
    meters: float


def surface(table, words, usual, haks=()):
    """The picture for what somebody says of a floor, a wall or a roof. usual: what it is where they say nothing. -> Surface"""
    if file := FILE.search(words):
        page = ownlooks.picture_of(file[0].strip(), haks).convert("RGB")
        return Surface(page, file[0].strip(), "Stone", surfaces.METERS)
    hit = found(table, words)
    row, spot = hit or found(table, usual)
    told = words if hit else f"{words} {usual}"
    there = [gamepictures.swatches()[name] for name in row.pictures if name in gamepictures.swatches()]
    much = next((share for stuff, share in TAKES if re.fullmatch(stuff, spot[0], re.I)), 0.8)
    means = NATURE if much < 0.6 else STONES if much < 0.8 else {}
    plain = re.sub(rf"\b(?:dark |light |bright )?({'|'.join(means)})\b", lambda m: means[m[1].lower()], told, flags=re.I) if means else told
    wish, shade = color_of(plain, spot[0]), shade_of(told)
    lab = lambda swatch: colors.lab(swatch.color)
    if wish:
        away = lambda s: sum((a - b) ** 2 for a, b in zip(lab(s), wish)) ** 0.5
        best = min(there, key=away)
        if extreme := abs(wish[1]) + abs(wish[2]) < 0.03 and not 0.3 < wish[0] < 0.9:  # black sand is really black, and white stone white
            best, much = min(there, key=lambda s: abs(lab(s)[0] - wish[0])), max(much, 0.8)
        best = best if extreme or away(best) < LIKE else there[0]
    else:
        best = there[0] if not shade else min(there, key=lambda s: lab(s)[0] * -shade)
    page = gamepictures.opened(best.name, haks).convert("RGB")
    if wish and away(best) > NEAR:
        page, best_said = dyed(page, colors.rgb(wish), much), f"{best.name}, dyed"
    elif shade and not wish and (shade < 0) == (lab(best)[0] > (0.42 if shade < 0 else 0.62)):
        page, best_said = page.point(lambda v: min(255, round(v * (0.62 if shade < 0 else 1.35)))), f"{best.name}, {'darker' if shade < 0 else 'lighter'}"
    else:
        best_said = best.name
    return Surface(page, f"{re.sub(r'^(?:(?:an?|the|some|of|in|from|made)(?: |$))+', '', ' '.join(told.split()).lower()) or usual} ({best_said})", row.step, best.meters)


def darker(made_of, much):
    return made_of._replace(picture=made_of.picture.point(lambda v: round(much * v)), said=made_of.said)


def akin(made_of, other, much=0.55):
    """In a color that is near to that of another ground, and a little darker: earth under sand is no gray spot"""
    return made_of._replace(picture=dyed(made_of.picture, [0.85 * v for v in ImageStat.Stat(other.picture).mean[:3]], 0.8 if other.step == "Snow" else much))


def laid(page, meters, over=surfaces.METERS):
    """So often side by side that it covers `over` meters, and its stones stay as large as in the game"""
    many = max(1, min(4, round(over / max(0.5, meters))))
    if many == 1:
        return page
    side = min(1024, page.width * many) // many
    small, out = page.resize((side, side), Image.Resampling.LANCZOS), Image.new("RGB", (side * many, side * many))
    for x in range(many):
        for y in range(many):
            out.paste(small, (x * side, y * side))
    return out


class Wish(NamedTuple):
    """What a sentence says, still in its own words"""
    name: str
    land: Land
    first: str      # what stands before the first comma, which tells what land it is
    said: dict      # {"floor": "...", "wall": "..."}
    roads: list     # [(name, words, meters wide)]
    grounds: list   # [(name, words)]
    buildings: list  # [(masonry.Form, {"wall": words, "roof": words, "beam": words, "base": words})]
    heights: bool
    inside: bool
    high: float | None
    glow: tuple | None
    liquid: tuple | None  # (what is said of the liquid, of its bridges, of its banks: None where nothing is said)
    left: list      # what nobody here can make, in words for the user
    things: list    # words that are no ground and no building: trees, rocks, statues, or nothing at all


def single(word):
    word = word.lower().replace(" ", "")
    return re.sub(r"(?<=ch)es$|(?<!s)s$", "", word)


def words_of(text):
    """Takes a sentence apart -> Wish"""
    text, after = fronts.marked(" ".join(text.split()))
    title = NAMED.search(text)
    name = next((g for g in title.groups() if g), "") if title else ""
    text = SAID.sub("", text.replace(title[0], " ") if title else text).strip(" .!")
    text = AREA.sub("", text).strip(" ,.;") or text
    pieces = PARTS.split(text)
    first = fronts.plain(pieces[0])
    said, roads, grounds, buildings, left, things, heights, glow, context, before = {}, [], [], [], [], [], False, None, None, None
    wet = bridge = bank = None
    if FALLS.search(first):
        pieces[0] = FALLS.sub(" ", first)
    if hit := BESIDE.search(pieces[0]):
        wet, pieces[0] = hit["made"] + hit["what"], f"{pieces[0][:hit.start()]} {pieces[0][hit.end():]}"
    dry = pieces[0]
    if wet and FROZEN.search(wet):
        wet = None
        grounds.append(("Ice", {"own": "ice"}))
    things += [hit[0] for hit in PLANTS.finditer(dry)]
    high = None
    for n, piece in enumerate(pieces[::2]):
        gap = pieces[2 * n - 1] if n else ""
        if not gap.strip().lower().startswith(("with", "and")):  # a comma ends what was said of a building, "with" and "and" go on with it
            context = None
            if re.fullmatch(r"\W*reeds\W*", piece, re.I):
                before = None
        if size := HIGH.search(piece):
            high = float(size[1].replace(",", ".")) if size[1] else {"low": 3.5}.get(size["word"].lower(), 5.5)
        if n and (hit := BESIDE.search(piece)) and not BRIDGE.search(piece) and not BANK.search(piece):
            its, rest = hit["made"] + hit["what"], f"{piece[:hit.start()]} {piece[hit.end():]}"
            if FROZEN.search(its):
                grounds.append(("Ice", {"own": "ice"}))
            elif wet and kind_of(its, "")[0] != kind_of(wet, "")[0]:
                left.append(f"{hit['what']}: a tileset has one liquid, and that is the first one that was said")
            else:
                wet = wet or its
            if not FILLS.sub(" ", re.sub(r"\bhouses?\b", "x", rest)).strip():
                continue
            piece = rest  # "a tower by the lake"
        form = next(((f, hit) for f in masonry.FORMS if (hit := re.search(rf"\b(?:{f.words})\b", piece, re.I)) and not (f.name == "Tent" and "camp" in hit[0].lower())), None)
        place = any(re.search(rf"\b(?:{words})\b", piece, re.I) for words, _ in LIVED) if n == 0 else False
        if shown := fronts.SAID.search(piece):
            context = {"like": after[int(shown[1])]}
            its, same = fronts.form_of(piece, form and form[0]), 1 + sum("like" in words and one.name.startswith(fronts.form_of(piece, None).name) for one, words in buildings)
            buildings.append((its if same == 1 else its._replace(name=f"{its.name[:29]} {same}"), context))
            before = None
            continue
        if GLOW.search(piece):
            glow = color_of(piece) or colors.meant("bright blue")
        elif BRIDGE.search(piece):
            bridge = BRIDGE.sub(" ", piece)
            if hit := BESIDE.search(bridge):
                wet = wet or hit["made"] + hit["what"]
                bridge = f"{bridge[:hit.start()]} {bridge[hit.end():]}"
        elif FALLS.search(piece):
            left.append(f"{FALLS.search(piece)[0]}: a tileset can't have one yet, but make_it finds such a thing to place")
        elif n and BANK.search(piece):
            bank = BANK.sub(" ", piece)
        elif ROOF.search(piece) and not (form and n == 0):
            words = ROOF.sub(" ", piece)
            (context or said).__setitem__("roof", words)
            before = context if context is not None else said, "roof"
        elif BEAM.search(piece) and context is not None:
            context["beam"] = BEAM.sub(" ", piece)
        elif (road := ROADS.search(piece)) and not form:
            what = single(road["what"]).capitalize()
            wide = {"wide": 4.5, "broad": 4.5, "narrow": 2.0, "small": 2.0}.get((road["wide"] or "").lower(), 2.5 if what in ("Path", "Trail", "Track", "Footpath", "Lane") else 4.0)
            words = {"own": ROADS.sub(lambda m: m["made"] or " ", piece)}
            roads.append((what, words, wide))
            before = words, "own"
        elif n and GRAIN.search(piece):
            things.append("wheat")
            before = None
        elif (green := GREENS.search(piece)) and not form and n:
            words = {"own": GREENS.sub(" ", piece)}
            what, stuff = single(green["what"]).capitalize(), found(GROUNDS, words["own"])
            grounds.append((single(stuff[1][0]).capitalize() if stuff and what in ("Patch", "Field", "Clearing") else what, words))
            before = words, "own"
        elif form and not (place and not re.match(rf"\s*(?:an? |the |some )?(?:[\w-]+ )?(?:{form[0].words})\b", piece, re.I)):
            context = {"wall": piece.replace(form[1][0], " ")}
            buildings.append((form[0], context))
            before = context, "base"
        elif WALL.search(piece):
            heights |= bool(HEIGHTS.search(piece))
            words, its = WALL.sub(" ", piece), context if context is not None else said
            if found(WALLS, words) or colors.meant(words.lower()) or "wall" not in its:  # "and cliffs" says nothing new of what they are made of
                its["wall"] = words
            before = context if context is not None else said, "base"
        elif n and PLANTS.search(piece):
            things.append(piece)
            before = None  # "oak trees and reeds": those reeds are no roof
        elif HEIGHTS.search(piece):
            heights = True
        elif FLOOR.search(piece):
            said["floor"] = FLOOR.sub(" ", piece)
            before = None
        elif n and (found(GROUNDS, piece) or found(WALLS, piece)) and before:  # "of wood and stone": the second one is for its foot
            before[0].setdefault(before[1], piece)
        elif n and found(GROUNDS, piece):
            said.setdefault("floor", piece)
        elif n and (rest := " ".join(FILLS.sub(" ", piece).split())) and not any(row.words and re.search(rf"\b(?:{row.words})\b", piece, re.I) for row in LANDS) and not INSIDE.search(piece):
            things.append(rest)
            before = None
    heights |= bool(HEIGHTS.search(first))
    whole = f"{first} {text}"
    land = next(row for row in LANDS if re.search(rf"\b(?:{row.words})\b", first, re.I) or not row.words)
    inside = bool(INSIDE.search(whole)) or land.inside and not OUTSIDE.search(whole)
    if not buildings and not inside:
        for words, names in LIVED:
            if re.search(rf"\b(?:{words})\b", first, re.I):
                buildings = [(next(f for f in masonry.FORMS if f.name == one), {}) for one in names]
                break
    stuff = re.search(r"\b(?:of|from) (.+)", dry, re.I) if land.words else None
    if stuff and found(WALLS, stuff[1]) and not found(WALLS, said.get("wall", "")):
        said["wall"] = f"{said.get('wall', '')} {stuff[1]}"
    if "floor" not in said:  # "a red desert", "pink grass": what the land is called tells its ground, too
        said["floor"] = dry.replace(stuff[0], " ") if stuff and not inside else dry
    if not wet and not any(name == "Ice" for name, _ in grounds) and (shore := SHORES.search(text)):
        wet = f"{shore[0]} water"
    return Wish(name or titled(first), land, first, said, roads, grounds, buildings, heights, inside, high, glow, (wet, bridge, bank) if wet else None, left, things)


def kind_of(words, land):
    """What a liquid is -> (the name of its brush, the game's picture or the color that it is dyed with). land: what is said of the land, for the color of its water"""
    for its, name, looks in LIQUIDS:
        if re.search(rf"\b(?:{its})\b", words, re.I):
            return name, looks
    if color := color_of(re.sub(r"\b(?:clear|blue[- ]green)\b", " ", words, flags=re.I)):
        return "Water", "#{:02x}{:02x}{:02x}".format(*(round(0.55 * v) for v in colors.rgb(color)))  # water is darker than what is painted in its color
    return "Water", next(picture for where, picture in WATERS if re.search(rf"\b(?:{where})\b", f"{words} {land}", re.I) or not where)


def titled(words):
    """A name of at most 40 letters: "a snowy dwarven town" -> "Snowy Dwarven Town" """
    words = re.sub(r"[^\w '-]", " ", re.sub(r"^\s*(?:an?|the|some)\s+", "", words, flags=re.I))
    out = ""
    for word in words.split():
        if len(out) + len(word) > 30:
            break
        out = f"{out} {word if word in ('of', 'the', 'in', 'and', 'with', 'a', 'an') and out else word[:1].upper() + word[1:]}".strip()
    return re.sub(r"(?: (?:of|the|in|and|with|an?))+$", "", out) or "New Land"


def file_name(name):
    """Whole words of it, for a hak has at most 16 letters: "Snowy Dwarven Town" -> "snowy_dwarven" """
    words = re.findall(r"[a-z0-9]+", name.lower())
    out = words[0][:16] if words else "new_land"
    for word in words[1:]:
        if len(out) + 1 + len(word) > 16:
            break
        out += f"_{word}"
    return re.sub(r"(?:_(?:of|the|in|and|with|an?))+$", "", out)


def known(name, home):
    """The prefix of a tileset of this name that was made before, so that the same sentence changes it and doesn't make a second one"""
    for path in sorted(home.glob("*/tileset.json")):
        try:
            one = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if one.get("name", "").lower() == name.lower():
            return one.get("prefix")


PLAIN = {"pattern": "solid", "size": 512, "rows": 1, "cols": 1, "stagger": False, "tint": [0.5, 0.5, 0.5], "mortar": [0.3, 0.3, 0.3], "joint": 1, "seed": 1}


def design_of(text, folder, home, haks=()):
    """-> (the design, its files {"art/x.png": where it lies}, [what was understood], [what was left out]). The pictures and the buildings are written into the folder"""
    wish, files, told, left = words_of(text), {}, [], []
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    land, left = wish.land, [*wish.left]

    def picture(key, made_of, over=surfaces.METERS):
        path = folder / f"{key}.png"
        laid(made_of.picture, made_of.meters, over).save(path)
        files[f"art/{key}.png"] = str(path)
        return {**PLAIN, "file": f"art/{key}.png"}
    ground = surface(GROUNDS, wish.said.get("floor", ""), land.ground, haks)
    wall = surface(WALLS, wish.said.get("wall", ""), land.wall, haks)
    told += [f"Ground: {ground.said}", f"Walls{' and cliffs' if wish.heights else ''}: {wall.said}"]
    dark, top = darker(wall, 0.72), darker(wall, 0.12) if wish.inside else ground
    design = {"name": wish.name, "description": re.sub(r"(?:[\s,:;-]|\b(?:and|with|of|an?|the|by|in)\b)+$", "", textwrap.shorten(text, 120, placeholder="")), "interior": wish.inside, "floorSurface": ground.step, "doors": True, "paletteLabels": True,
              "textures": {"floor": picture("floor", ground), "wall": picture("wall", wall), "trim": picture("trim", dark), "cap": picture("cap", top)}}
    design["geometry"] = {"wallHeight": min(10, max(3.5, wish.high or (4.0 if wish.inside else 3.5)))}
    if wish.glow:
        design["geometry"]["glowStrip"] = {"height": 1.6, "color": [round(v / 255, 2) for v in colors.rgb(wish.glow)]}
        told.append("A glowing line along the walls")
    roads = wish.roads or ([] if wish.heights or wish.inside else [("Road", {}, 4.0)])
    for n, (name, words, wide) in enumerate(roads[:MOST["crossers"]]):
        made_of = surface(GROUNDS, words.get("own", ""), land.road, haks)
        design.setdefault("crossers", []).append({"name": unused(name, design.get("crossers", ())), "strref": 63641, "width": wide, "surface": made_of.step, "texture": picture(f"road{n}", made_of),
                                                  **({"edge": "straight"} if made_of.step in ("Carpet", "Wood", "Metal") else {})})
        told.append(f"{name}, {wide:g} m wide: {made_of.said}")
    if wish.heights:
        design["heights"] = {"step": 5}
        told.append("Heights: raise and lower the ground, with cliffs, stairs and a lift, 5 m each")
    if wish.liquid and wish.heights:
        left.append(f"{kind_of(wish.liquid[0], wish.first)[0].lower()}: a liquid and cliffs don't go together in one tileset yet")
    elif wish.liquid:
        (name, looks), (_, bridge, said) = kind_of(wish.liquid[0], f"{wish.first} {land.ground}"), wish.liquid
        bank = (surface(GROUNDS, said, "mud", haks) if said and (found(GROUNDS, said) or color_of(said)) else darker(ground, 0.55) if wish.inside or ground.step == "Sand" else surface(GROUNDS, "ash" if name == "Lava" or land.ground == "ash" else "gravel" if ground.step in ("Snow", "Stone") else "mud", "mud", haks))
        its = {"kind": "lava" if name == "Lava" else "water", "file": "art/liquid.png"}
        if looks.startswith("#"):
            page = dyed(gamepictures.opened("ttr01_water01", haks).convert("RGB"), ImageColor.getrgb(looks), 0.95)
        else:
            page, its["game"] = gamepictures.opened(looks, haks).convert("RGB"), looks
        page.save(folder / "liquid.png")
        files["art/liquid.png"] = str(folder / "liquid.png")
        if bridge and (found(GROUNDS, bridge) or found(WALLS, bridge)):
            deck = surface(GROUNDS, bridge, "planks", haks) if found(GROUNDS, bridge) else surface(WALLS, bridge, "stone", haks)
            its["deck"] = {"file": picture("deck", deck)["file"], "surface": deck.step or ("Wood" if re.search(r"wood|plank|log|timber", bridge, re.I) else "Stone")}
        design["terrains"] = [{"name": unused(name, design.get("crossers", ())), "strref": 63493 if name == "Lava" else 5631, "surface": bank.step or "Mud", "texture": picture("bank", bank), "liquid": its}]
        told.append(f"{name}{'' if looks.startswith('#') else f' ({looks})'}, with banks of {bank.said}." + (f" Where a road goes over it there is a bridge{f': {deck.said}' if 'deck' in its else ''}" if design.get("crossers") else ""))
    for n, (name, words) in enumerate(wish.grounds[:MOST["terrains"] - len(design.get("terrains", ()))]):
        if wish.heights:
            left.append(f"{name.lower()}: another ground and cliffs don't go together in one tileset yet")
            continue
        made_of = surface(GROUNDS, words.get("own", ""), land.road, haks)
        design.setdefault("terrains", []).append({"name": unused(name, [*design.get("crossers", ()), *design.get("terrains", ())]), "strref": 9312, "surface": made_of.step, "texture": picture(f"ground{n}", made_of)})
        told.append(f"{name}: {made_of.said}")
    left += [f"{one[0].lower()}: a tileset has at most {most} of these" for many, most in ((roads, MOST["crossers"]), (wish.grounds, MOST["terrains"] - bool(wish.liquid and not wish.heights))) for one in many[most:]]
    general = {part: wish.said[part] for part in ("roof", "beam") if part in wish.said}
    for form, words in dict((form.name, (form, words)) for form, words in reversed(wish.buildings)).values():
        file = f"art/{form.name.lower().replace(' ', '_')}.glb"
        path = folder / Path(file).name
        if like := words.pop("like", None) or fronts.taken(form):
            try:
                form, its = fronts.built(form, like, path)
            except ValueError as err:
                left.append(f"{form.name} after {Path(like).name}: {err}")
            else:
                files[file] = str(path)
                design.setdefault("features", []).append(masonry.feature(form, file))
                told.append(f"{form.name}, {form.size[0]} x {form.size[1]} tiles, {its}")
                continue
        words = {**general, **words}
        house = surface(WALLS, words.get("wall", ""), land.house if form.doors and form.name != "Tower" else "stone" if land.house in ("plaster", "planks") else land.house, haks)
        over, usual = words.get("roof", words.get("wall", "") if form.name == "Tent" else ""), "canvas" if form.name == "Tent" else land.roof
        if usual == "snow covered" and colors.meant(over.lower()) and not found(ROOFS, over):
            usual = "slate"  # who wants a blue roof wants to see it, and no blue snow
        flat = form.flat and bool(re.search(r"\bflat\b", over or usual, re.I)) and not re.search(r"\bpointed\b", over, re.I)
        roof = house if flat and not found(ROOFS, over) else surface(ROOFS, over, "shingles" if usual == "flat" else usual, haks)
        framed = bool(re.search(r"plstr|plaster|wall02|planks|wood", house.said.rpartition("(")[2]))  # only what is light between its beams has beams
        base = surface(WALLS, words.get("base", ""), "stone", haks) if framed or "base" in words or form.name == "Well" else darker(house, 0.75)
        beam = gamepictures.opened(BEAMS[land.beam], haks).convert("RGB")
        stuff = {"wall": stuffed("wall", house), "roof": stuffed("roof", roof), "base": stuffed("base", base), "beam": masonry.Stuff("beam", beam.convert("RGBA"), 2.75),
                 "dark": masonry.Stuff("dark", None, 1, (0.01, 0.01, 0.012, 1)), "window": masonry.Stuff("window", None, 1, (1.0, 0.72, 0.3, 1), True)}
        masonry.built(form, stuff, path, flat, framed)
        files[file] = str(path)
        design.setdefault("features", []).append(masonry.feature(form, file))
        told.append(f"{form.name}, {form.size[0]} x {form.size[1]} tiles: " + {"Tent": roof.said, "Well": f"{base.said}, roof {roof.said}"}.get(
            form.name, house.said + (", flat roof" if flat and roof is house else f", {'flat ' * flat}roof {roof.said}" if form.roofed else "")))
    if "features" in design:
        design["features"].reverse()
    for words in list(dict.fromkeys([*wish.things, *land.life])):
        its = design.setdefault("features", [])
        if len(its) >= MOST["features"]:
            if words in wish.things:
                left.append(f"{words}: a tileset holds {MOST['features']} buildings and things, and it is full")
            continue
        file = f"art/life{len(its)}.glb"
        try:
            name, blocks, many = planted(words, folder / Path(file).name)
        except ValueError:
            left.append(f"{words}: nobody here knows a shape for it")
            continue
        if any(one["name"] == name for one in its):  # "giant mushrooms" and the mushrooms that grow there anyway
            continue
        files[file] = str(folder / Path(file).name)
        its.append({"name": name, "size": [1, 1], "parts": [{"shape": "model", "file": file, "solid": False}, *blocks]})
        told.append(f"{name}, {many} on a tile" if many > 1 else name)
    if not strewn.PLAIN.search(text) and (more := strewn.looks("cave" if wish.inside and land.ground in ("gravel", "dirt") else "" if wish.inside else "ash" if land.ground == "ash" else ground.step, lambda words: akin(surface(GROUNDS, words, "dirt", haks), ground))):
        for n, parts in enumerate(more):
            file = f"art/strewn{n}.glb"
            glb.write(folder / Path(file).name, parts)
            files[file] = str(folder / Path(file).name)
            design.setdefault("features", []).append({"name": f"Strewn {n + 1}", "strewn": True, "size": [1, 1], "parts": [{"shape": "model", "file": file, "solid": False}]})
        told.append(f"The ground has {len(more)} more looks, with patches and what lies about there. They come by themselves where somebody paints it")
    if not design.get("features"):
        design.pop("features", None)
    if old := known(wish.name, home):
        design["prefix"] = old
    else:
        design["hak"] = file_name(wish.name)
    return design, files, told, left


def planted(words, path):
    """Trees, rocks or a statue as something of the tileset: one, or a loose group of one that is turned and a little larger or smaller, and of what is low as much as covers the tile -> (its name, where nobody walks, how many). ValueError: there is no such shape"""
    words = re.sub(r"^(?:(?:an?|the|some|many|few|of|old|with)(?: |$))+", "", words.strip(), flags=re.I)
    shapes, _, _, told, _ = maker.made(words, code="life", seed=7)
    shape = told[0][1]
    least, high = glb.box(shapes)
    half = max(abs(v) for v in (*least[:2], *high[:2]))
    if half > 4.9:
        shapes = [part.moved(lambda p: tuple(c * 4.6 / half for c in p)) for part in shapes]
        half = 4.6
    far = 4.5 - 1.1 * half
    many = min(GROUP, max(1, FULL // sum(len(part.faces) for part in shapes))) if far > 1.2 and re.search(r"(?:(?<!s)s|cacti)$", words.split(" of ")[0]) else 1
    least, high = glb.box(shapes)
    foot = 0.9 if shape and shape.name in maker.GROWN and shape.name != "hedge" else 0.85 * max(high[0] - least[0], high[1] - least[1])
    parts, blocks = [], []
    low = shape is not None and shape.name in maker.GROWN and not shape.solid  # people walk through it
    row, most = 0, max(1, FULL // sum(len(part.faces) for part in shapes))
    if low and shape.name == "wheat":  # a whole field
        row = min(round(8.8 / (high[0] - least[0])), math.isqrt(most))
        fill = [9.7 / row / (high[way] - least[way]) for way in (0, 1)]  # the fields beside it go on with it
        shapes = [part.moved(lambda p: (fill[0] * (p[0] - (least[0] + high[0]) / 2), fill[1] * (p[1] - (least[1] + high[1]) / 2), p[2])) for part in shapes]
    if low:
        many = row * row or min(9, most)
    for n in range(many):
        angle, size = math.radians(70 + 120 * n), (1.0, 0.82, 1.1)[n % 3] if many > 1 else 1.0
        x, y = (min(far, 2.9) * math.cos(angle), min(far, 2.9) * math.sin(angle)) if many > 1 else (0.0, 0.0)
        c, s = math.cos(2.4 * n), math.sin(2.4 * n)
        if row:
            x, y, size, (c, s) = (n % row + 0.5) * 9.7 / row - 4.85, (n // row + 0.5) * 9.7 / row - 4.85, 1.0, ((1, 0), (0, 1), (-1, 0), (0, -1))[n * 7 // 3 % 4]
        elif low and many > 1:
            x, y = 3.8 * math.sqrt((n + 0.3) / many) * math.cos(2.39996 * n), 3.8 * math.sqrt((n + 0.3) / many) * math.sin(2.39996 * n)
        turn = lambda p, c=c, s=s: (c * p[0] - s * p[1], s * p[0] + c * p[1], p[2])
        for part in shapes:
            new = part.moved(lambda p, x=x, y=y, size=size, turn=turn: (x + size * turn(p)[0], y + size * turn(p)[1], size * p[2]), turn)
            new.name = f"{part.name or 'thing'}{n}"
            parts.append(new)
        if not low:
            blocks.append({"shape": "blocker", "x": round(x, 2), "y": round(y, 2), "width": round(max(0.4, foot * size), 2), "depth": round(max(0.4, foot * size), 2)})
    glb.write(path, parts)
    return " ".join(re.sub(r"[^A-Za-z0-9 _-]", "", words).split()).title()[:32], blocks, many


def stuffed(name, made_of):
    page = made_of.picture
    return masonry.Stuff(name, (page if max(page.size) <= 512 else page.resize((512, 512), Image.Resampling.LANCZOS)).convert("RGBA"), made_of.meters)


def unused(name, others):
    """A brush needs a name of its own, of letters only"""
    name, taken, n = re.sub(r"[^A-Za-z]", "", name)[:14] or "Ground", {one["name"].lower() for one in others} | {"wall", "floor", "doorway", "eraser"}, 0
    new = name
    while new.lower() in taken:
        n += 1
        new = name + "BCDEFG"[n - 1]
    return new


def room():
    """Where the pictures and the buildings of a sentence lie until the tile maker has them"""
    return allowed.TEMP / "from_words"


def in_use(new):
    """Whether an area of a module has a tileset that was made here. new: with files {name: bytes}"""
    ours = {path.parent.name[:5] for path in tilesets.HOME.glob("tilesets/*/tileset.json")}
    return any(str(demands.opened(data).get("Tileset", "")).lower() in ours for name, data in new.files.items() if name.endswith(".are"))
