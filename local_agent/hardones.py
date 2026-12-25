"""Ten hard wishes with 24 to 50 demands each, and by hand what must be true of the saved module then. The libraries say themselves which demands they understand and what they find of
them; what stands here is apart from that, so that no library can praise itself. It only reads files, so it counts the work of any model in the same way:

    runtime\\python.exe local_agent\\trials.py siege court                    the local model builds, then it is counted
    runtime\\python.exe local_agent\\trials.py count siege "C:\\...\\X.mod"     what somebody else has built

Whoever mends anything for these wishes must not look at what was missing in those of APART: only how many were met is told of them."""
import math
import re

import colors
import creatures
import gameplay
import roomsense
import wardrobe
from module_check import load_gff
from saved import CHEST, CLOAK, apart, busy, quests, snowy, words_for

APART = ("manor", "oasis")
HANDS, HEAD, HOSTILE = (16, 32), 1, 1
FAMILY = {"red": "red", "blue": "blue|turquoise", "green": "green|olive", "white": "white|light gray|beige", "black": "black|dark gray", "brown": "brown|tan|olive|dark orange", "gold": "gold|yellow|orange",
          "purple": "purple|magenta", "yellow": "yellow|gold", "gray": "gray"}
DYES = {"Cloth1Color": "Cloth 1", "Leather1Color": "Leather 1", "Metal1Color": "Metal 1"}


# ---- what is there ------------------------------------------------------------------------------------------
def has(one, name):
    """A variable that a library gave to somebody"""
    return next((str(value.get("Value")) for value in one["fields"].get("VarTable") or () if str(value.get("Name")) == name), "")


def worn(built, one, slot):
    """All fields of what somebody wears there, or None"""
    item = next((item for item in one["fields"].get("Equip_ItemList", ()) if item.struct_id == slot), None)
    if item is None or "BaseItem" in item:
        return item
    try:
        return wardrobe.blueprint(str(item.get("EquippedRes", "")), built.files, built.haks)
    except ValueError:
        return item


def in_color(built, one, color, slot=CHEST):
    """By its name, or by what dye its main cloth, leather or metal has"""
    if re.search(rf"\b{color}", one["worn"].get(slot, "")):
        return True
    item = worn(built, one, slot) or {}
    metal = re.search("plate|mail|steel|armor|helm", one["worn"].get(slot, ""))
    return any(re.search(FAMILY[color], colors.called(colors.seen(layer, built.haks)[int(item[name])])) for name, layer in DYES.items() if name in item and (metal or layer != "Metal 1"))


def hair(built, one):
    return colors.called(colors.seen("Hair", built.haks)[min(int(one["fields"].get("Color_Hair", 0)), colors.MOST)])


def humans(built):
    """Everybody but animals and monsters"""
    return [one for one in built.people if int(one["fields"].get("Race", 6)) <= 6]


def items(built):
    """[words] of everything that lies in something or is carried, with what is written on it"""
    def inside(holder):
        for item in holder.get("ItemList") or ():
            try:
                fields = item if "BaseItem" in item else wardrobe.blueprint(str(item.get("InventoryRes") or item.get("TemplateResRef") or ""), built.files, built.haks)
            except ValueError:
                fields = item
            text = " ".join(next(iter(fields[key].entries.values()), "") for key in ("Description", "DescIdentified") if key in fields)
            yield f"{creatures.called(fields)} {text} {item.get('InventoryRes', '')}".lower()
    return [one for area in built.areas for key in ("Placeable List", "Creature List") for holder in load_gff(built.files[f"{area}.git"])[0].get(key, ()) for one in inside(holder)]


def traps(built):
    """[(its kind, how hard it is to find)] of all that is trapped"""
    return [(key.split()[0], int(one.get("TrapDetectDC", 0))) for area in built.areas for key in ("Placeable List", "Door List", "TriggerList")
            for one in load_gff(built.files[f"{area}.git"])[0].get(key, ()) if int(one.get("TrapFlag", 0))]


def texts(built):
    """All that can be read or heard: names, signs, what people say, the journal"""
    return " ".join([*map(words_for, built.areas.values()), *(one["words"] for one in (*built.people, *built.things, *built.doors)), *(one["says"] for one in built.people), *journal(built)]).lower()


def journal(built):
    return [str(next(iter(entry["Text"].entries.values()), "")) for one in (load_gff(built.files["module.jrl"])[0].get("Categories", ()) if "module.jrl" in built.files else ()) for entry in one.get("EntryList", ())]


def ways(built):
    return [one for one in gameplay.transitions(built.files)[0] if one["to_area"]] if built.files else []


def wet(built, one, meters=15):
    """Whether water is so near"""
    corner = built.plan.land(one["area"]).corner
    return any("water" in name.lower() and math.dist((x * 10, y * 10), one["at"]) <= meters for (x, y), (name, _) in corner.items())


# ---- demands: each gives check(module before, module after) -----------------------------------------------------
def of(check):
    """A demand that asks only for how it is now"""
    return lambda old, new: bool(new.areas) and bool(check(new))


people = lambda many, words: of(lambda b: len(b.who(words)) >= many)
thing = lambda words, many=1: of(lambda b: len(b.what(words)) >= many)
known = lambda words: of(lambda b: re.search(words, texts(b)))
heard = lambda words: of(lambda b: any(re.search(words, one) for one in b.sounds))
carried = lambda words, many=1: of(lambda b: sum(bool(re.search(words, one)) for one in items(b)) >= many)
inside, outside = of(lambda b: any(map(b.inside, b.areas))), of(lambda b: any(not b.inside(area) for area in b.areas))
area_like = lambda words: of(lambda b: any(re.search(words, f"{b.plan.tileset(area).title} {words_for(b.areas[area])}".lower()) for area in b.areas))
weather = lambda *names: of(lambda b: any(sum(int(area.get(name, 0)) for name in names) > 0 for area in b.areas.values()))
dark = of(lambda b: any(int(area.get("IsNight", 0)) for area in b.areas.values()))
fog = of(lambda b: any(int(area.get("SunFogAmount", 0)) + int(area.get("MoonFogAmount", 0)) >= 10 for area in b.areas.values()))
quest = lambda many=2: of(lambda b: any(entries >= many for entries in quests(b)))
no_heaps = of(lambda b: b.people and not b.heaped())
all_reached = of(lambda b: b.people and len(b.reached(b.people)) == len(b.people))
all_speak = of(lambda b: humans(b) and all(one["says"] for one in humans(b)))
all_dressed = of(lambda b: humans(b) and all(CHEST in one["worn"] for one in humans(b)))
linked = lambda many: of(lambda b: len({frozenset((one["from_area"], one["to_area"])) for one in ways(b)}) >= many)


def every(words, check, many=1):
    """All who are called so, and at least so many of them"""
    return of(lambda b: len(those := b.who(words)) >= many and all(check(b, one) for one in those))


def some(words, check, many=1):
    return of(lambda b: sum(bool(check(b, one)) for one in b.who(words)) >= many)


color = lambda name, slot=CHEST: lambda b, one: in_color(b, one, name, slot)
wears = lambda words, slot=CHEST: lambda b, one: re.search(words, one["worn"].get(slot, ""))
holds = lambda words: lambda b, one: any(re.search(words, one["worn"].get(slot, "")) for slot in HANDS)
does = lambda *doings: lambda b, one: has(one, "AU_DO") in doings
at_night = lambda *doings: lambda b, one: has(one, "AU_DO_N") in doings
says = lambda words=".": lambda b, one: re.search(words, one["says"].lower())
answers = lambda b, one: one["talks"]
woman, man = (lambda b, one: int(one["fields"].get("Gender", 0)) == 1), (lambda b, one: int(one["fields"].get("Gender", 0)) == 0)
race = lambda *numbers: lambda b, one: int(one["fields"].get("Race", 6)) in numbers
level = lambda low, high=60: lambda b, one: low <= sum(int(each["ClassLevel"]) for each in one["fields"].get("ClassList", ())) <= high
foe = lambda b, one: int(one["fields"].get("FactionID", 0)) == HOSTILE
fat = lambda b, one: int(one["fields"].get("Phenotype", 0)) == 2
moves = lambda b, one: has(one, "AU_DO") == "patrol"
haired = lambda words: lambda b, one: re.search(words, hair(b, one))
at_water = lambda b, one: wet(b, one)
sits = does("sit")
near = lambda words, meters=6: lambda b, one: any(other["area"] == one["area"] and other is not one and apart(one, other) <= meters for other in (*b.what(words), *b.who(words)))
sells = lambda b, one: bool(load_gff(b.files[f"{one['area']}.git"])[0].get("StoreList"))
all_of = lambda *checks: lambda b, one: all(check(b, one) for check in checks)


def together(words, many, meters=8):
    """So many things of a kind in one spot"""
    return of(lambda b: any(sum(other["area"] == one["area"] and apart(one, other) <= meters for other in b.what(words)) >= many for one in b.what(words)))


def locked(words="chest|coffer|strongbox|box"):
    return of(lambda b: any(int(one.get("Locked", 0)) and re.search(words, creatures.called(one).lower()) for area in b.areas for one in load_gff(b.files[f"{area}.git"])[0].get("Placeable List", ())))


WATER = of(lambda b: any("water" in name.lower() for area in b.areas for name in b.ground(area)))
KID = r"child|boy|girl|kid|.*\bkid_|pupil"
MERCHANT = r".*(?:merchant|trader|seller|monger|vendor|peddler)"
SMITH = r"(?:black|weapon|armou?r)?smith"
GUARD = r"guard|watch(?:man|men)|sentr"
HOME = r"(?:house|home|cottage|hut|cabin|villa|shack)s?\b"
INN = r"inn\b|.*tavern|.*slum inn"
GOODS = ".*(?:crate|barrel|sack|chest|keg|box)"
TALE = [("nobody stands in somebody else", no_heaps), ("one can walk to everybody", all_reached)]

HARD = {
    "town": ("make a small harbor town in the rain: a quay with two boats, an inn called The Drowned Rat, a smithy, a warehouse and four houses around a square with a well. Twelve people live there. Two guards in "
             "blue with halberds stand at the gate. The harbor master in a long black coat walks from the quay to the inn and back. Three fishermen mend their nets at the water. A blacksmith with a red beard works at "
             "his forge. A fat merchant sells fish at a stall, with crates and barrels around him. An old beggar woman in brown rags sits near the inn. Two children play at the well with a dog. A priestess in white "
             "prays. I want to hear gulls and waves. Everybody has something to say, and the harbor master tells of a ship that never came back: make a quest of that, with a journal", [
        ("outside", outside), ("water", WATER), ("rain", weather("ChanceRain")), ("two boats", thing(".*(?:boat|ship)", 2)), ("an inn", thing(INN)), ("called The Drowned Rat", known("drowned rat")),
        ("a smithy: a forge", thing(".*forge|smithy")), ("a warehouse", thing(".*(?:warehouse|storehouse|storage)")), ("four houses", thing(HOME, 4)), ("a well", thing(".*well\\b")),
        ("twelve people", of(lambda b: len(humans(b)) == 12)),
        ("two guards", people(2, GUARD)), ("the guards in blue", every(GUARD, color("blue"), 2)), ("with halberds", every(GUARD, holds("halberd"), 2)),
        ("the harbor master", people(1, ".*harbou?r ?master")), ("in a coat", every(".*harbou?r ?master", wears("coat"))), ("which is black", every(".*harbou?r ?master", color("black"))),
        ("he walks", every(".*harbou?r ?master", moves)),
        ("three fishermen", people(3, ".*fisher")), ("they mend nets", every(".*fisher", does("work"), 3)), ("at the water", every(".*fisher", at_water, 3)), ("nets", thing(".*\\bnets?\\b")),
        ("the blacksmith", people(1, SMITH)), ("he has a red beard", every(SMITH, haired("red|orange"))), ("he works", every(SMITH, does("work"))), ("at his forge", every(SMITH, near(".*forge|anvil"))),
        ("the merchant", people(1, MERCHANT)), ("he is fat", every(MERCHANT, fat)), ("he sells", some(MERCHANT, sells)), ("fish", thing(".*fish\\b")), ("at a stall", every(MERCHANT, near(".*(?:stall|market|table|counter|stand)", 5))),
        ("crates and barrels around him", every(MERCHANT, near(".*(?:crate|barrel)"))),
        ("the beggar", people(1, "beggar")), ("a woman", every("beggar", woman)), ("in brown", every("beggar", color("brown"))), ("she sits", every("beggar", does("sit", "beg", "rest"))), ("near the inn", every("beggar", near(INN, 15))),
        ("two children", people(2, KID)), ("they play", every(KID, lambda b, one: busy(one), 2)), ("at the well", every(KID, near(".*well\\b", 8), 2)), ("a dog", people(1, ".*(?:dog|hound)")),
        ("the priestess", some("priest|cleric", woman)), ("in white", every("priest|cleric", color("white"))), ("she prays", every("priest|cleric", does("pray", "worship"))),
        ("gulls and waves", of(lambda b: any(re.search("gull|bird", one) for one in b.sounds) and any(re.search("wave|water|sea|surf|ocean|lap", one) for one in b.sounds))),
        ("everybody speaks", all_speak), ("the lost ship", some(".*harbou?r ?master", says("ship"))), ("a quest in the journal", quest()), *TALE]),

    "siege": ("an army lies before the gate of a castle at night: eight tents around a big campfire, a catapult, weapon racks and a training dummy. The general in red plate with a red cloak talks with two officers at a "
              "table with a map. Four soldiers sit around the fire, and a bard plays for them. Two archers with bows watch the gate. A healer in a white robe looks after two wounded who lie on the ground. A smith works at an "
              "anvil. A prisoner in rags sits in a cage and begs for water. A horse stands beside the tents. Fog on the ground, and war drums far away. The general tells the player who the enemy is", [
        ("outside", outside), ("night", dark), ("a castle or its gate", known("castle|gate|wall|keep")), ("eight tents", thing(".*tent", 8)), ("a campfire", thing(".*(?:campfire|camp fire|bonfire|fire ?pit)")),
        ("a catapult", thing(".*(?:catapult|ballista|trebuchet)")), ("weapon racks", thing(".*(?:weapon ?rack|rack)", 2)), ("a training dummy", thing(".*dummy")),
        ("the general", people(1, "general|commander|warlord")), ("in red plate", every("general|commander|warlord", all_of(wears("plate"), color("red")))), ("with a red cloak", every("general|commander|warlord", color("red", CLOAK))),
        ("two officers with him", every(".*(?:officer|captain|lieutenant)", near("general|commander|warlord", 5), 2)), ("a table with a map", of(lambda b: any(near(".*\\bmaps?\\b", 3)(b, one) for one in b.what(".*table")))),
        ("four soldiers", people(4, "soldier")), ("they sit", some("soldier", sits, 4)), ("around the fire", some("soldier", near(".*fire", 6), 4)), ("a bard who plays", some(".*(?:bard|minstrel|musician|lutist|drummer)", does("play"))),
        ("two archers", people(2, "archer|.*bowm[ae]n")), ("with bows", every("archer|.*bowm[ae]n", holds("bow"), 2)), ("they watch", every("archer|.*bowm[ae]n", does("guard", "patrol", "stand"), 2)),
        ("the healer", people(1, "healer|medic|surgeon|cleric")), ("in white", every("healer|medic|surgeon|cleric", color("white"))), ("beside the wounded", every("healer|medic|surgeon|cleric", near(".*(?:wounded|injured)", 5))),
        ("two wounded who lie there", some(".*(?:wounded|injured)", does("sleep", "rest"), 2)), ("a smith at work", some(SMITH, does("work"))), ("at an anvil", some(SMITH, near("anvil", 4))),
        ("a prisoner in a cage", some("prisoner|captive", near(".*cage", 2))), ("in rags", every("prisoner|captive", wears("rag|tatter|torn|prison"))), ("who begs for water", some("prisoner|captive", says("water"))),
        ("a horse", people(1, ".*(?:horse|pony|steed)")), ("fog", fog), ("drums", heard("drum|war")), ("the general says who the enemy is", some("general|commander|warlord", all_of(answers, says("enem|king|lord|castle")))), *TALE]),

    "den": ("a smugglers' cave by the sea with three ways out: to the beach, up into an old barn, and a secret one behind crates. Each of them has a trap, and that of the secret one is the hardest to find. Five "
            "smugglers live there. A half-orc woman in black leather with two daggers leads them. Two play cards at a table, one sleeps on a bedroll, one guards the way to the beach. In a hidden store lie ten "
            "crates and barrels, and a locked chest with gold, gems and a letter that shows that the mayor is paid. A captured customs officer sits in a corner and tells the player where the key is. I want to hear "
            "dripping water. It is made for a level 4 party", [
        ("a cave", area_like("cave|mine|underdark|cavern")), ("the beach", area_like("beach|shore|coast|sea")), ("the barn", area_like("barn|farm|stable")), ("three ways out", linked(3)),
        ("a trap for each", of(lambda b: len(traps(b)) >= 3)), ("one is harder to find", of(lambda b: len({hard for _, hard in traps(b)}) > 1)), ("a secret way", known("secret|hidden|conceal")),
        ("five smugglers", people(5, ".*smuggl")), ("a woman leads them", some(".*(?:leader|boss|captain|chief|smuggl)", all_of(woman, race(5)))), ("in black leather", some(".*(?:leader|boss|captain|chief|smuggl)", all_of(race(5), color("black")))),
        ("with two daggers", some(".*(?:leader|boss|captain|chief|smuggl)", lambda b, one: all("dagger" in one["worn"].get(slot, "") for slot in HANDS))),
        ("two sit at a table", some(".*smuggl", all_of(sits, near(".*table", 3)), 2)), ("cards", known("\\bcards?\\b")), ("one sleeps", some(".*smuggl", does("sleep"))), ("on a bedroll", some(".*smuggl", near(".*(?:bedroll|bed)", 2.5))),
        ("one stands guard", some(".*smuggl", does("guard"))), ("ten crates and barrels", thing(".*(?:crate|barrel)", 10)), ("together in the store", together(".*(?:crate|barrel)", 8, 12)), ("a locked chest", locked()),
        ("gold in it", carried("gold")), ("gems", carried("gem|ruby|emerald|sapphire|diamond|topaz|garnet|amethyst|opal|pearl")), ("the letter", carried("letter|note|ledger")), ("it names the mayor", carried("mayor")),
        ("the customs officer", people(1, ".*(?:customs|officer|captive|prisoner)")), ("he sits", some(".*(?:customs|officer|captive|prisoner)", does("sit", "rest"))), ("he tells of the key", some(".*(?:customs|officer|captive|prisoner)", says("\\bkey"))),
        ("a key", carried("\\bkey")), ("dripping water", heard("drip|water|drop")), ("who fits level 4", some(".*smuggl", level(2, 6), 4)), *TALE]),

    "academy": ("a school of magic: an entrance hall, a library, a classroom, a laboratory, a dormitory with four beds and an observatory. The headmistress, an old elf in a purple robe with a staff, stands in the entrance hall "
                "and greets the player. Four teachers, one each for fire, ice, illusions and necromancy, and each wears a color that fits. In the classroom the fire teacher speaks to six pupils who sit at desks. A gnome works in "
                "the laboratory with potions, a pupil reads in the library, another sleeps in the dormitory. A ghost haunts the library. A golem guards a door. Soft magical light and sounds, and a quest: a forbidden book is gone", [
        ("inside", inside), ("a library: bookcases", thing(".*(?:bookcase|bookshel|library)", 3)), ("a classroom: desks", thing(".*(?:desk|table)", 4)), ("a laboratory", thing(".*(?:alchem|laborator|cauldron|potion|flask|apparatus)")),
        ("a dormitory: four beds", thing(".*\\b(?:bed|bunk|cot)s?\\b", 4)), ("an observatory", thing(".*(?:telescope|orrery|observatory|star|globe|astrolabe)")), ("six rooms", of(lambda b: sum(len(roomsense.found(b.plan.land(area))) for area in b.areas if b.inside(area)) >= 6)),
        ("the headmistress", people(1, ".*(?:headmistress|headmaster|archmage|principal)")), ("an elf, and a woman", some(".*(?:headmistress|archmage|principal)", all_of(woman, race(1)))),
        ("in purple", some(".*(?:headmistress|archmage|principal)", color("purple"))), ("a robe", some(".*(?:headmistress|archmage|principal)", wears("robe"))), ("with a staff", some(".*(?:headmistress|archmage|principal)", holds("staff"))),
        ("she greets the player", some(".*(?:headmistress|archmage|principal)", says("welcome|greet|hello|good (?:day|evening|morning)"))),
        ("four teachers", people(4, ".*(?:teacher|professor|master of|instructor|lecturer|magister)")), ("one of fire", known("fire|flame|pyro")), ("one of ice", known("\\bice|frost|cold|cryo")), ("one of illusions", known("illusion")),
        ("one of necromancy", known("necromanc|\\bdeath")), ("the one of fire in red", some(".*(?:fire|flame|pyro)", color("red"))), ("the one of ice in blue or white", some(".*(?:\\bice|frost|cryo)", lambda b, one: in_color(b, one, "blue") or in_color(b, one, "white"))),
        ("the one of necromancy in black", some(".*necromanc", color("black"))), ("six pupils who sit", some(".*(?:pupil|student|apprentice|novice)", sits, 6)), ("the lesson is taught", some(".*(?:fire|flame|pyro)", lambda b, one: one["says"] or has(one, "AU_DO") == "talk")),
        ("a gnome", some(".*(?:gnome|alchemist|assistant)", race(2))), ("he works", some(".*(?:gnome|alchemist|assistant)", all_of(race(2), does("work")))), ("potions", thing(".*(?:potion|flask|bottle|alchem)")),
        ("a pupil reads", some(".*(?:pupil|student|apprentice|novice)", does("read"))), ("a pupil sleeps", some(".*(?:pupil|student|apprentice|novice)", does("sleep"))), ("a ghost", people(1, ".*(?:ghost|spirit|specter|spectre)")),
        ("among the books", some(".*(?:ghost|spirit|specter|spectre)", near(".*book", 10))), ("a golem", people(1, ".*golem")), ("it stands guard", some(".*golem", does("guard"))), ("magical sounds", heard("mag|hum|chime|spell|energy|crystal")),
        ("a quest about the book", of(lambda b: any(entries >= 2 for entries in quests(b)) and re.search("book|tome", " ".join(journal(b)).lower()))), *TALE]),

    "pass": ("a snowy mountain pass with a road, a frozen stream with a bridge, and an inn halfway up. It snows, and the wind howls. Outside a broken cart lies beside the road with spilled crates, and wolf tracks lead to a cave. "
             "Inside the inn a fire burns, a dwarf keeps the bar, a cook works in the kitchen, and three travelers in fur sit at a table. A worried woman in a green cloak asks for help: her husband, a trader, never arrived. In the "
             "cave three wolves and a bigger one guard him; he is wounded and alive. When one brings him the news, he tells the way he was attacked. Make a quest with three steps of it, for level 3, and a reward", [
        ("outside", outside), ("snow on the ground", of(snowy)), ("it snows", weather("ChanceSnow")), ("wind", of(lambda b: any(int(one.get("WindPower", 0)) for one in b.areas.values()) or any("wind" in one for one in b.sounds))),
        ("a road", of(lambda b: any(re.search("road|path|trail|street", str(what).lower()) for area in b.areas for tile in b.plan.land(area).tiles() for what in b.plan.land(area).edges_of(*tile)))), ("a stream or ice", of(lambda b: any(
            re.search("water|stream|ice|river", name.lower()) for area in b.areas for name in b.ground(area)) or any(re.search("stream|river|water", str(what).lower()) for area in b.areas for tile in b.plan.land(area).tiles() for what in b.plan.land(area).edges_of(*tile)))),
        ("a bridge", of(lambda b: b.what(".*bridge") or any(b.plan.bridges(area) for area in b.areas))), ("the inn", known("\\binn\\b|tavern")), ("a broken cart", thing(".*(?:cart|wagon)")), ("spilled crates beside it", of(lambda b: any(near(".*(?:crate|barrel|sack|box)", 8)(b, one) for one in b.what(".*(?:cart|wagon)")))),
        ("the inside of the inn", inside), ("a cave", area_like("cave|cavern|den")), ("ways between all three", linked(2)), ("a fire inside", thing(".*(?:fireplace|hearth|fire)")), ("a dwarf at the bar", some(".*(?:dwarf|innkeep|barkeep|keeper)", all_of(race(0), near(".*(?:bar|counter)\\b", 5)))),
        ("a cook who works", some("cook|chef", does("work"))), ("a kitchen", thing(".*(?:stove|oven|kitchen)")), ("three travelers", people(3, "travel")), ("in fur", some("travel", wears("fur|hide|winter|pelt"), 3)), ("they sit at a table", some("travel", all_of(sits, near(".*table", 3)), 3)),
        ("the woman", some(".*(?:woman|wife|marta|anna|elsa|worried)", woman)), ("in a green cloak", of(lambda b: any(woman(b, one) and in_color(b, one, "green", CLOAK) for one in b.people if CLOAK in one["worn"]))), ("she asks for help", of(lambda b: any(woman(b, one) and re.search("husband", one["says"].lower()) for one in b.people))),
        ("she can be answered", of(lambda b: any(woman(b, one) and one["talks"] for one in b.people))), ("the trader", people(1, ".*(?:trader|merchant|husband)")), ("in the cave", some(".*(?:trader|merchant|husband)", lambda b, one: re.search("cave|cavern|den", f"{b.plan.tileset(one['area']).title} {words_for(b.areas[one['area']])}".lower()))),
        ("he is wounded: he lies or sits", some(".*(?:trader|merchant|husband)", does("sleep", "rest", "sit"))), ("he tells of the attack", some(".*(?:trader|merchant|husband)", says("wol[fv]|attack"))), ("four wolves", people(4, ".*(?:wolf|wolves|warg)")), ("they are foes", every(".*(?:wolf|warg)", foe, 4)),
        ("one is stronger", of(lambda b: len({sum(int(each["ClassLevel"]) for each in one["fields"]["ClassList"]) for one in b.who(".*(?:wolf|warg)")}) > 1)), ("fit for level 3", every(".*(?:wolf|warg)", level(1, 6), 4)), ("a quest with three steps", quest(3)), *TALE]),

    "market": ("market day on a town square at noon: eight stalls with different goods, for fish, bread, cloth, weapons, potions, fruit, jewelry and pottery, each with somebody behind it who praises their goods and really sells them. "
               "A crowd of ten walks around, among them a noblewoman in a blue dress with her guard, and two children. A juggler dances, a bard plays, a pickpocket in gray waits in a corner. A fountain in the middle, banners in red "
               "and gold, chickens and a stray cat. Two guards in red patrol. I want to hear a crowd", [
        ("outside", outside), ("a town", area_like("city|town|village|square|market|rural")), ("by day", of(lambda b: b.areas and not any(int(one.get("IsNight", 0)) for one in b.areas.values()))), ("eight stalls", thing(".*(?:stall|market|side table|table|stand|booth|counter)", 8)),
        *((goods, known(words)) for goods, words in (("fish", "fish"), ("bread", "bread|baker"), ("cloth", "cloth|tailor|silk|weaver"), ("weapons", "weapon|sword|blade"), ("potions", "potion|alchem|herb"), ("fruit", "fruit|apple|berr"), ("jewelry", "jewel|ring|gem"), ("pottery", "potter|\\bpots?\\b|\\bvase"))),
        ("eight who sell", people(8, ".*(?:merchant|seller|monger|vendor|trader|baker|tailor|weaver|smith|alchemist|jeweler|jeweller|potter|grocer|herbalist|stallkeeper)")), ("each praises something", some(".*(?:merchant|seller|monger|vendor|trader|baker|tailor|weaver|smith|alchemist|jeweler|jeweller|potter|grocer|herbalist|stallkeeper)", says(), 8)),
        ("eight shops", of(lambda b: sum(len(load_gff(b.files[f"{area}.git"])[0].get("StoreList", ())) for area in b.areas) >= 8)), ("a crowd", of(lambda b: len(humans(b)) >= 20)), ("the noblewoman", some(".*(?:noble|lady|baroness|countess)", woman)), ("in blue", some(".*(?:noble|lady|baroness|countess)", color("blue"))),
        ("a dress", some(".*(?:noble|lady|baroness|countess)", wears("dress|gown|robe"))), ("her guard is with her", some(".*(?:noble|lady|baroness|countess)", near(".*(?:guard|escort)", 4))), ("two children", people(2, KID)), ("a juggler who dances", some(".*(?:juggler|jester|acrobat)", does("dance"))),
        ("a bard who plays", some(".*(?:bard|minstrel|musician)", does("play"))), ("a pickpocket", people(1, ".*(?:pickpocket|thief|cutpurse)")), ("in gray", some(".*(?:pickpocket|thief|cutpurse)", color("gray"))), ("a fountain", thing(".*fountain")), ("banners", thing(".*(?:banner|flag|pennant)", 2)),
        ("chickens", people(2, ".*(?:chicken|hen\\b|rooster)")), ("a cat", people(1, ".*\\bcat\\b")), ("two guards in red", some(".*guard", color("red"), 2)), ("they patrol", some(".*guard", moves, 2)), ("the crowd is heard", heard("crowd|market|people|talk|city|town|voices")), *TALE]),

    "manor": ("a haunted manor on two floors in a storm at night. Downstairs an entrance hall with a grand staircase, a dining room with a table laid for twelve, a kitchen and a library with a secret door. Upstairs a master "
              "bedroom, a nursery with a cradle and toys, and an attic. A butler with pale skin in a black suit opens the door and warns the player. A ghostly lady in white walks the upper floor, a ghost child plays in the nursery, "
              "and an armor in the hall comes alive and attacks. Cobwebs, candles, torn curtains, a portrait of the family. Behind the secret door lies a diary that tells who killed the lady. A trapped chest upstairs. Thunder, creaking "
              "wood and a music box. Make a quest: bring the lady peace", [
        ("inside", inside), ("two floors", of(lambda b: sum(map(b.inside, b.areas)) >= 2)), ("stairs between them", linked(1)), ("dark", of(lambda b: any(int(one.get("IsNight", 0)) for one in b.areas.values()))), ("a storm", of(lambda b: any(int(one.get("ChanceLightning", 0)) for one in b.areas.values()) or any(re.search("thunder|storm", one) for one in b.sounds))),
        ("a dining table", thing(".*table")), ("laid for twelve", of(lambda b: len(b.what(".*(?:chair|stool|bench)")) >= 12)), ("plates or glasses on it", thing(".*(?:plate|dish|goblet|cup|glass|food|bottle)", 3)), ("a kitchen", thing(".*(?:stove|oven|cauldron|kitchen)")), ("a library", thing(".*book", 3)),
        ("a secret door", known("secret|hidden")), ("a master bedroom", thing(".*\\bbed\\b")), ("a cradle", thing(".*(?:cradle|crib)")), ("toys", thing(".*(?:toy|doll|teddy|rocking)")), ("an attic", known("attic")),
        ("the butler", people(1, ".*(?:butler|servant)")), ("in a black suit", some(".*(?:butler|servant)", color("black"))), ("pale", some(".*(?:butler|servant)", lambda b, one: re.search("light|white|gray|beige|pink", colors.called(colors.seen("Skin", b.haks)[int(one["fields"].get("Color_Skin", 0))])))), ("he warns", some(".*(?:butler|servant)", all_of(answers, says("leave|beware|warn|careful|turn back|not safe|danger")))),
        ("the lady", some(".*(?:lady|ghost|spirit)", woman)), ("in white", some(".*(?:lady|ghost|spirit)", all_of(woman, color("white")))), ("she walks", some(".*(?:lady|ghost|spirit)", moves)), ("the ghost child", some(KID, lambda b, one: "ghost" in one["words"] or "spirit" in one["words"])), ("near its toys", some(KID, near(".*(?:toy|doll|cradle|crib|teddy)", 8))),
        ("an armor that attacks", some(".*(?:armor|armour|helmed horror|animated|suit)", foe)), ("cobwebs", thing(".*(?:web|cobweb)")), ("candles", thing(".*candle", 2)), ("curtains", thing(".*(?:curtain|drape)")), ("a portrait", thing(".*(?:portrait|painting|picture)")), ("the diary", carried("diary|journal")), ("it tells who did it", carried("kill|murder|poison")),
        ("a trapped chest", of(lambda b: any(kind == "Placeable" for kind, _ in traps(b)))), ("creaking wood or a music box", heard("creak|wood|music|box|door")), ("a quest about the lady", of(lambda b: any(entries >= 2 for entries in quests(b)) and re.search("lady|peace|rest", " ".join(journal(b)).lower()))), *TALE]),

    "mine": ("an old dwarven mine for a party of level 5, on two levels. Above: the entrance with a cart track, three miners who fled and tell what happened, and a dwarf foreman with a gray beard who gives the quest. Below: "
             "tunnels with four groups of goblins, the last with a shaman, and at the end an ogre chief. Six traps, the deeper the harder, never on the way in. Five chests with loot that fits, the best one with the ogre: a magic "
             "hammer of our own called Deepsong. A shrine where one can rest, glowing mushrooms, picks and shovels, ore. It gets darker the deeper one goes", [
        ("a mine", area_like("mine|cave|cavern|underdark|dungeon")), ("two levels", of(lambda b: len(b.areas) >= 2)), ("a way between them", linked(1)), ("a cart or its track", of(lambda b: b.what(".*(?:cart|track|rail)") or any(re.search("track|rail", str(what).lower()) for area in b.areas for tile in b.plan.land(area).tiles() for what in b.plan.land(area).edges_of(*tile)))),
        ("three miners", people(3, ".*miner")), ("they tell what happened", some(".*miner", says("goblin|ogre|attack|fled|ran|monster"), 2)), ("the foreman", people(1, ".*(?:foreman|overseer)")), ("a dwarf", some(".*(?:foreman|overseer)", race(0))), ("with a gray beard", some(".*(?:foreman|overseer)", haired("gray|white"))), ("he gives a quest", some(".*(?:foreman|overseer)", answers)),
        ("the quest is in the journal", quest()), ("four groups of goblins", of(lambda b: len(b.who(".*goblin")) >= 8 or sum(name.endswith(".ute") for name in b.files) >= 4)), ("a shaman", people(1, ".*shaman")), ("the ogre chief", people(1, ".*ogre")), ("they are foes", every(".*(?:goblin|ogre)", foe, 3)),
        ("the ogre is stronger", some(".*ogre", level(5))), ("nobody is too strong for level 5", every(".*(?:goblin|ogre)", level(1, 10))), ("six traps", of(lambda b: len(traps(b)) >= 6)), ("not all alike", of(lambda b: len({hard for _, hard in traps(b)}) >= 3)),
        ("five chests with loot", of(lambda b: sum(bool(one.get("ItemList")) or bool(str(one.get("OnOpen", ""))) for area in b.areas for one in load_gff(b.files[f"{area}.git"])[0].get("Placeable List", ()) if int(one.get("HasInventory", 0))) >= 5)), ("Deepsong", of(lambda b: any(name.endswith(".uti") and "deepsong" in creatures.called(load_gff(data)[0]).lower() for name, data in b.files.items()))),
        ("it lies in a chest", carried("deepsong")), ("it is magic", of(lambda b: any(load_gff(data)[0].get("PropertiesList") for name, data in b.files.items() if name.endswith(".uti") and "deepsong" in creatures.called(load_gff(data)[0]).lower()))), ("a shrine", thing(".*(?:shrine|altar)")), ("mushrooms", thing(".*(?:mushroom|fung)", 2)), ("picks and shovels", thing(".*(?:pick|shovel|tool)")), ("ore", thing(".*(?:ore|vein|crystal|nugget|rock|boulder)")),
        ("nothing leads nowhere", of(lambda b: not gameplay.transitions(b.files)[1])), *TALE]),

    "court": ("I want to make a dining hall filled with the king and his loyal servants. Do their dialogue and clothes, and make it a castle interior. The queen in a blue dress sits beside him. Six guests sit at the long table, "
              "one of them an ambassador from the desert in white. Two maids serve, a cook works at the stove in the kitchen beside the hall, a jester dances, a bard plays. Four guards: two at the door, two beside the throne. A thief in "
              "chains kneels before the king, and the player may speak for him: the king lets him go or not. Banners in blue and gold, many candles, food on the table, and soft music", [
        ("a castle inside", of(lambda b: any(b.inside(area) and re.search("castle|palace|keep|hall|interior", f"{b.plan.tileset(area).title} {words_for(b.areas[area])}".lower()) for area in b.areas))), ("a long table", thing(".*table")), ("a throne", thing(".*throne")),
        ("the king", of(lambda b: len(b.who("king\\b")) == 1)), ("he sits on a throne", some("king\\b", all_of(sits, near(".*throne", 3)))), ("dressed as a king", some("king\\b", lambda b, one: CHEST in one["worn"] and not re.search("commoner|peasant", one["worn"][CHEST]))), ("he talks with the player", some("king\\b", answers)),
        ("the queen", some("queen", woman)), ("in blue", some("queen", color("blue"))), ("she sits beside him", some("queen", all_of(sits, near("king\\b", 5)))), ("six guests", people(6, ".*(?:guest|noble|lord|lady|ambassador|duke|baron|count)")), ("they sit at the table", some(".*(?:guest|noble|lord|lady|ambassador|duke|baron|count)", all_of(sits, near(".*table", 3)), 6)),
        ("the ambassador", people(1, ".*ambassador")), ("in white", some(".*ambassador", color("white"))), ("two maids", some(".*(?:maid|servant)", woman, 2)), ("a cook at work", some("cook|chef", does("work"))), ("at the stove", some("cook|chef", near(".*(?:stove|oven)", 4))), ("a jester who dances", some(".*(?:jester|fool)", does("dance"))), ("a bard who plays", some(".*(?:bard|minstrel|musician)", does("play"))),
        ("four guards", some(".*guard", does("guard", "stand"), 4)), ("two beside the throne", some(".*guard", near(".*throne", 6), 2)), ("the thief", people(1, ".*(?:thief|prisoner|criminal)")), ("before the king", some(".*(?:thief|prisoner|criminal)", near("king\\b", 10))), ("the king speaks about him", some("king\\b", says("thief|guilty|mercy|crime|stole|steal|sentence|free"))),
        ("banners", thing(".*(?:banner|flag|tapestr)", 2)), ("candles", thing(".*(?:candle|chandelier)", 2)), ("food on the table", thing(".*(?:food|plate|meat|bread|fruit|dish|cup|goblet)", 3)), ("music", of(lambda b: any(int(one["AreaProperties"].get("MusicDay", 0)) for one in (load_gff(b.files[f"{area}.git"])[0] for area in b.areas) if "AreaProperties" in one))),
        ("everybody is dressed", all_dressed), ("everybody speaks", all_speak), *TALE]),

    "oasis": ("a desert oasis at sunset: a pool with palms, sand around it, five tents. A caravan rests there: four camels or oxen, two wagons. The caravan master in a yellow robe trades silk and spices. Three guards with "
              "scimitars, one of them walks around the camp. Two women draw water from the pool. An old storyteller sits at the fire, and four listen to him. A veiled fortune teller in purple tells the player their future. Hot wind, and a flute", [
        ("outside", outside), ("a desert", area_like("desert|sand|oasis|dune")), ("water", WATER), ("palms", thing(".*(?:palm|tree|cactus)", 2)), ("five tents", thing(".*tent", 5)), ("four animals", people(4, ".*(?:camel|ox|horse|donkey|mule|pony)")), ("two wagons", thing(".*(?:wagon|cart|caravan)", 2)),
        ("the caravan master", people(1, ".*(?:caravan|master|trader|merchant)")), ("in yellow", some(".*(?:caravan|master|trader|merchant)", color("yellow"))), ("he trades", some(".*(?:caravan|master|trader|merchant)", sells)), ("silk and spices", known("silk|spice")), ("three guards", people(3, ".*guard")), ("with scimitars", some(".*guard", holds("scimitar"), 3)),
        ("one walks around", some(".*guard", moves)), ("two women at the pool", some(".*", all_of(woman, at_water), 2)), ("the storyteller sits", some(".*(?:storyteller|story teller|bard|teller of)", sits)), ("at the fire", some(".*(?:storyteller|story teller|bard|teller of)", near(".*fire", 6))), ("four listen", of(lambda b: len([one for one in humans(b) if has(one, "AU_DO") == "sit"]) >= 5)),
        ("the fortune teller", some(".*(?:fortune|seer|oracle)", woman)), ("in purple", some(".*(?:fortune|seer|oracle)", color("purple"))), ("she tells the future", some(".*(?:fortune|seer|oracle)", answers)), ("wind", heard("wind|desert")), *TALE])}


def counted(right):
    """[(what was asked for, whether it is there)] -> "31 of 33, 93 %". Never rounded up: 94.9 is 94"""
    met = sum(bool(fine) for _, fine in right)
    return f"{met} of {len(right)}, {100 * met // max(1, len(right))} %"


def found(name, built, before=None, note=lambda *_: None):
    """What of this wish the saved module holds -> [(demand, whether it is there)]. A check that breaks down has found nothing"""
    out = []
    for words, check in HARD[name][1]:
        try:
            out.append((words, bool(check(before, built))))
        except (KeyError, ValueError, IndexError, TypeError, AttributeError) as err:
            out.append((words, False))
            note(f"{words}: {type(err).__name__} {err}")
    return out
