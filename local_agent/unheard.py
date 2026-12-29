"""Ten more hard wishes, the fourth set, written down on 2026-12-29 before anything was tried with them: first all the texts, then what is asked of each. Whoever mends the tools doesn't read them here,
and is told only how many demands were met and what kinds of faults there were, in general words: otherwise their number would tell how well these ten were mended for, and not how the next wish of a user goes.
The rule is that of `unseen.py`, and they are counted as those of `hardones.py`."""
import math
import re

import hardones
from fresh import creature, hatted, hooded, on_head, pays
from hardones import (all_of, answers, area_like, BARD, BEDROLL, BEDS, below, BOOKS, CAGE, CANDLES, CART, color, CRATES, dark, DESK, does, drawn, either, every, fat, FIRE, foe, fog, GATE, haired, HEAD, heard, held, holds,
                      inside, is_a, KID, known, level, linked, locked, man, MERCHANT, monsters, moves, named, near, of, old, on_watch, outside, people, quest, race, says, SEATS, SHOVELS, sells, sits, some, sunset, TABLE, TALE, TENT,
                      thing, TOYS, traps, WAGONS, WATER, WATER_SOUND, wears, weather, WIND, woman)
from module_check import load_gff
from saved import snowy
from unseen import either_of, scripts, SHOWN

WISHES = {
    "toll": "The south gate of a walled city on a rainy morning. Nobody gets in without paying: two guards with halberds stand left and right of the gate, and in front of it the toll clerk Berrin, a thin man in a green coat, sits at a desk with a ledger and a strongbox. A queue of seven people waits on the road, one behind "
            "the other: a pilgrim with a staff, a farmer's wife with a basket of eggs, a carpenter, two nuns, a knight in shining armor and, last of all, a hooded woman named Yssa who keeps looking back. A wagon loaded with hay stands beside the road with an ox before it, and a sergeant with a spear searches it. A beggar sits "
            "against the wall, and a stray dog sleeps next to him. On a notice board hang three wanted posters, one of them shows Yssa. She asks the player to bring her into the city unseen and gives a silver ring for it; the sergeant pays 60 gold to whoever hands her over. Puddles and mud, and somewhere in the city a bell strikes",
    "museum": "hi! can you build me a museum of curiosities, at night when its closed. one big hall with at least eight glass cases or pedestals: a dragon skull, a mummy in its coffin, an old crown, a stuffed bear, a meteorite, the armor of a dead king, a broken statue and a painting of a crying woman. The night watchman Piet is an "
              "old fat guy with a lantern, he walks his round through the hall and complains about his knees. The director, professor Amalia Quist, gray hair, brown dress, is still working in her office next door (desk, bookshelves, a globe, candles). in the cellar below are the storerooms with crates and shelves and thats where two "
              "burglars in black hide, one of them is a halfling. The stone in the crown is fake and only Amalia knows. The mummy wakes up if somebody touches the crown!! quest: find out who swapped the stone, 500 gold from Amalia. the door to the cellar is locked and the watchman has the key. creaking floor, a clock ticking",
    "stones": "A ring of nine standing stones in a clearing of an old oak forest under the full moon. In the middle is an altar with bowls of fruit and a silver sickle on it. Seven druids in white and green robes stand in a circle around the altar, all with their faces to it, and sing. The archdruid Maelis, a very old woman with white hair "
              "and antlers on her head, stands at the altar with a staff. A white stag and two wolves lie peacefully between the stones. At the edge of the clearing the young woodcutter Dorn hides behind a bush with his axe and watches: he has felled the oldest oak. Its stump, north of the circle, glows. Fireflies, mist on the ground, an "
              "owl calls, crickets chirp, and blue mushrooms grow around the stones. When the player talks to Maelis, she asks them to plant an acorn in the stump before sunrise, and gives them a cloak of leaves for it",
    "tomb": "Make an excavation in the desert for a group of level 8: above the camp of the scholars, below the tomb. Above: four white tents, a table with maps, broken pots, water barrels, ropes, shovels, and a stair that leads down. Professor Hadrian Voss, with a grey beard, beige clothes and a sun hat, quarrels with the guide Samira, "
            "who has a curved dagger and a blue scarf and warns everybody of a curse. Four diggers rest in the shade, one of them has a fever and lies on a bed roll. Two camels. Below, three rooms one after the other: an antechamber with two jackal statues, a room full of sand with giant beetles that attack and a trap, and the burial "
            "chamber with a golden sarcophagus, four jars and a treasure chest. Four skeletons in rusty mail guard it, and the dead queen Neferet attacks as a mummy whoever comes too close. It's dark down there, only a few torches burn. Blazing sun above and a dry wind. The professor pays 800 gold for the golden mask of the queen, Samira "
            "wants it to stay where it is",
    "baths": "The public baths of a rich city. A big hall with columns and a warm pool in the middle, and steam everywhere. Livia, a young woman in a white tunic with black hair, stands behind a counter at the entrance, hands out towels and takes two coppers from everybody. Three senators in togas sit on marble benches and gossip about the "
             "emperor. A fat banker lies on a couch, and a half-orc rubs his back. An old philosopher with a long beard and a young officer in a red cloak stand at the edge of the pool and argue about the war. In the next room is a small cold pool, and in the boiler room a dwarf called Brokk, black with soot, shovels coal into a "
             "furnace while a boy brings him firewood. A changing room with six cupboards, and somebody has forced one of them open. Palms in pots, statues of nymphs, oil lamps, splashing water and voices that echo. A snake hides in a basket of towels. Everybody has an opinion about who the thief is",
    "quarry": "A granite quarry where convicts work, on a hot afternoon, and next to it the house of the overseer that one can go into. In the quarry ten convicts in grey rags break stones with pickaxes, all in a row along the rock face, and two more push a cart. There is a wooden crane, blocks of stone lie in heaps, and a palisade with a gate "
              "closes it all off. Four guards with crossbows, two of them at the gate. The overseer Rurik, a huge bald man with a scar, in black leather and with a whip, stands in the middle and shouts. Old Tam, a convict with a white beard, has found something in the rock that glows, and whispers about it to the player. In the house: a "
              "bed, a table with two chairs, a map on the wall, a raven in a cage and a locked chest with what was taken from the convicts, among it a magic pickaxe of our own called Stonebiter. Rurik's wife Ilse, blonde, in a plain brown dress, mends a shirt; she pities the convicts and tells where the key is. Hammering, dust, a dog "
              "barks. The quest: get Tam out alive",
    "orphans": "I'd like something for midwinter: a snowy street in a town in the evening, and an orphanage in it that one can enter. Street: snow falls, five street lamps burn, a snowman, a sledge, a frozen fountain, three carol singers in red scarves, a baker woman who sells gingerbread at a stall, and an old homeless man on a bench "
               "who freezes. Orphanage: a big room with a fireplace, a long table with ten bowls, a stove and a cat, and a dormitory with ten beds. Mother Agathe, stout, in a grey dress with a white apron, stirs the soup. Nine children: three sleep in their beds, four play with toys in front of the fireplace, two sit at the table. "
               "Mister Crell, a tall thin man all in black, stands at the door with a paper: if nobody pays 1000 gold by midnight, the house is his. The old man on the bench is the brother of the founder and knows where the will is hidden. Mother Agathe asks the player for help and gives a knitted scarf that keeps the cold away",
    "drow": "an outpost of the dark elves deep in the underdark for characters around level 10, on the shore of a black lake. Purple light, glowing mushrooms, big webs between the rocks. The priestess Zilvra, a drow with white hair in a purple robe, holds a whip and stands before an altar with a statue of a spider. Six drow warriors in "
            "black armor with short swords: two guard the entrance, four sit around a table and gamble. In a cage sit two dwarves and a deep gnome named Wimble, all three in rags. A mind flayer sells potions and poisons. A laboratory with flasks and a cauldron. Two giant spiders lurk in a side tunnel and attack everybody. The drow leave "
            "the player alone as long as nobody frees the slaves. Wimble whispers where the key lies: in a chest behind the altar, and the chest has a trap. Water drips, something chitters in the dark. Whoever brings Wimble home gets 400 gold and a ring that lets one see in the dark",
    "trial": "A trial for murder in the courthouse of a big city. The judge Ottilie Brand, an old woman in a black robe with a white wig, sits at a raised desk with a hammer. In front of her the accused, Jonas, a pale young baker in a grey shirt, stands in chains between two guards. On the left the prosecutor, a sharp woman in red, on the right "
             "the defender, a fat man in a blue coat who has fallen asleep on his chair. Six jurors sit on two benches at the side, a clerk writes everything down at a small table, and ten townspeople watch from the benches in the back; among them Jonas' mother Berta weeps. On a table lie a bloody knife and a hat. A nervous innkeeper "
             "is the witness and lies. A statue of justice with scales, flags, tall candlesticks, a clock. People murmur. The player may speak up: the judge sets Jonas free or sends him to the gallows, depending on what they found out. Berta begs the player to find the real murderer",
    "galleon": "a pirate ship at anchor in a quiet bay at dawn: the deck, and below it a second area with the captain's cabin and the hold. Captain Moira Flint, a tall woman with black hair, a red coat and a big hat, stands at the wheel with a saber. Eight pirates on deck: two scrub the planks, two play dice at a barrel, one keeps watch at the "
               "bow, one plays the accordion, one sleeps on a pile of ropes and the cook peels potatoes. Four cannons, two on each side, with cannonballs next to them. A parrot. In the cabin a bed, a desk with sea charts, a globe and a locked chest. In the hold twenty barrels and crates, rats, and a prisoner: Lucio, the son of the "
               "governor, in torn fine clothes and tied up. The first mate Jory, a man with a blue bandana and an eyepatch, plans a mutiny and wants to win the player for it. Gulls, waves, creaking wood. Lucio promises 700 gold if somebody brings him to shore",
}

QUEUE = r".*(?:pilgrim|farmer|wife|carpenter|nun\b|sister|knight|yssa)"
BURGLAR, DRUID, DIGGER, BATHER = r".*(?:burglar|thief|robber)", r".*druid", r".*(?:digger|worker|labou?rer)", r".*senator"
CONVICT, SINGER, ORPHAN, DROW = r".*(?:convict|prisoner|\btam\b)", r".*(?:singer|carol)", KID + r"|.*orphan", r".*(?:drow|dark el[fv])"
SLAVE, JUROR, CROWD, PIRATE = r".*(?:slave|dwarf|dwarves|wimble)", r".*(?:juror|jury)", r".*(?:towns|spectator|onlooker|citizen|commoner|audience|berta)", r".*(?:pirate|sailor|cook)"
STONES = named(r"(?:standing|rune|monolith|menhir|megalith|druid)\w* ?stones?|stones?\b|menhirs?|monoliths?|obelisks?|megaliths?", r"grave|tomb|head|altar|mile|broken")
ALTAR, MUMMY, COFFIN = named("altar"), r".*(?:mummy|neferet)", named(r"coffins?\b|sarcophag|casket")
LAMPS, CLOCK, WEBS = named(r"lanterns?|lamps?\b|torch|lamp ?post|street ?light"), "clock|tick", named(r"(?:cob)?webs?\b|cocoon")


# ---- what those before had no word for ----------------------------------------------------------------------------
def stands(words):
    """A building or a gate may be a thing, a door or a part of the ground"""
    return of(lambda b: b.what(named(words)) or any(re.search(rf"\b(?:{words})", one["words"]) for one in b.doors) or any(re.search(words, str(one).lower()) for area in b.areas for one in b.plan.land(area).fixed.values()) or drawn(b, words))


def middle(those):
    return tuple(sum(one["at"][axis] for one in those) / len(those) for axis in (0, 1))


def in_a_ring(those, many):
    """Whether so many stand around their middle, about equally far from it, and without a wide gap"""
    for area in {one["area"] for one in those}:
        ring = [one for one in those if one["area"] == area]
        if len(ring) < many:
            continue
        heart = middle(ring)
        far = [math.dist(one["at"], heart) for one in ring]
        turns = sorted(math.atan2(one["at"][1] - heart[1], one["at"][0] - heart[0]) for one in ring)
        gaps = [b - a for a, b in zip(turns, turns[1:] + [turns[0] + 2 * math.pi])]
        if min(far) > 1 and max(far) <= 1.5 * min(far) and max(gaps) <= 2.2 * 2 * math.pi / len(ring):
            return True
    return False


def in_a_row(those, many, gap=5, broad=3):
    """Whether so many stand one beside or behind the other: along one line, none far from the next"""
    for area in {one["area"] for one in those}:
        row = [one for one in those if one["area"] == area]
        if len(row) < many:
            continue
        a, b = max(((one, other) for one in row for other in row), key=lambda two: math.dist(two[0]["at"], two[1]["at"]))
        long = math.dist(a["at"], b["at"]) or 1
        way = [(b["at"][axis] - a["at"][axis]) / long for axis in (0, 1)]
        along = sorted((one["at"][0] - a["at"][0]) * way[0] + (one["at"][1] - a["at"][1]) * way[1] for one in row)
        aside = [abs((one["at"][1] - a["at"][1]) * way[0] - (one["at"][0] - a["at"][0]) * way[1]) for one in row]
        if long >= many - 1 and max(aside) <= broad and all(y - x <= gap for x, y in zip(along, along[1:])):
            return True
    return False


def looks_at(words):
    """Whether somebody is turned to the nearest of these"""
    def check(b, one):
        those = [other for other in (*b.what(words), *b.who(words)) if other["area"] == one["area"] and other is not one]
        if not those:
            return False
        to = min(those, key=lambda other: math.dist(other["at"], one["at"]))["at"]
        x, y = (float(one["fields"][f"{axis}Orientation"]) for axis in "XY")
        return x * (to[0] - one["at"][0]) + y * (to[1] - one["at"][1]) > 0.5 * math.hypot(x, y) * math.dist(to, one["at"])
    return check


def far_from(words, meters):
    """In the same area, and at least so far from all of these"""
    return lambda b, one: (those := [other for other in (*b.what(words), *b.who(words)) if other["area"] == one["area"] and other is not one]) and all(math.dist(other["at"], one["at"]) >= meters for other in those)


def sides(words, of_what):
    """Two of them, on two sides of one other: the way from one to the other leads past it"""
    def check(b):
        for heart in b.who(of_what):
            those = [one["at"] for one in b.who(words) if one["area"] == heart["area"] and one["at"] != heart["at"]]
            if any((a[0] - heart["at"][0]) * (c[0] - heart["at"][0]) + (a[1] - heart["at"][1]) * (c[1] - heart["at"][1]) < 0 for a in those for c in those):
                return True
        return False
    return of(check)


def last_of(words, who, before):
    """Whether this one stands farther from there than all others"""
    def check(b):
        goal, those = b.who(before), b.who(words)
        far = lambda one: math.dist(one["at"], goal[0]["at"])
        return goal and len(those) > 1 and (last := b.who(who)) and far(last[0]) >= max(map(far, those))
    return of(check)


holder_of = lambda who, words: of(lambda b: any(re.search(who, holder["words"]) and re.search(words, item) for holder, item in held(b)))
lies = does("sleep", "lie", "rest")
quarrels = does("argue", "quarrel", "talk", "shout", "threaten", "talk angry")
in_the_dark = of(lambda b: any(b.inside(area) or int(one.get("IsNight", 0)) for area, one in b.areas.items()))
by_day = of(lambda b: any(not int(one.get("IsNight", 0)) for area, one in b.areas.items() if not b.inside(area)))
tells = lambda words: of(lambda b: any(re.search(words, text.lower()) for text in scripts(b)))

CHECKS = {
    "toll": [
        ("outside", outside), ("rain", weather("ChanceRain")), ("by day", by_day), ("a gate", stands("gates?|gatehouse|portcullis")), ("a city wall", stands("city wall|walls?")), ("two guards", people(2, r".*guard")), ("halberds", some(r".*guard", holds("halberd"), 2)), ("they stand at the gate", some(r".*guard", near(GATE, 8), 2)),
        ("Berrin", people(1, ".*berrin")), ("a man", every(".*berrin", man)), ("a green coat", every(".*berrin", color("green"))), ("he sits at a desk", some(".*berrin", all_of(sits, near(DESK, 3)))), ("a ledger", thing(named(r"ledger|books?\b|tome"))), ("a strongbox", thing(named(r"strong ?box|chest|coffer|cash"))), ("he asks for the toll", some(".*berrin", says("toll|pay|gold|copper|coin"))),
        ("seven in the queue", people(7, QUEUE)), ("one behind the other", of(lambda b: in_a_row(b.who(QUEUE), 7))), ("the pilgrim has a staff", some(".*pilgrim", holds("staff"))), ("two nuns", some(r".*(?:\bnun|sister)", woman, 2)), ("a knight in armor", some(".*knight", wears("plate|mail|armor"))), ("Yssa", people(1, ".*yssa")), ("a woman", every(".*yssa", woman)),
        ("a hood", some(".*yssa", hooded)), ("she is the last", last_of(QUEUE, ".*yssa", ".*berrin")), ("a wagon", thing(WAGONS)), ("hay", thing(named(r"hay\b|straw|bales?"))), ("an ox", people(1, r".*\b(?:ox|oxen|cow|bull)\b")), ("the ox at the wagon", some(r".*\b(?:ox|oxen|cow|bull)\b", near(WAGONS, 7))),
        ("the sergeant with a spear", some(".*sergeant", holds("spear"))), ("the sergeant at the wagon", some(".*sergeant", near(WAGONS, 5))), ("a beggar sits", some(".*beggar", sits)), ("a dog sleeps beside", some(r".*dog\b", all_of(lies, near(".*beggar", 4)))), ("a notice board", thing(named(r"notice|bill ?board|board\b|poster"))), ("wanted posters", known("wanted")),
        ("a quest", quest()), ("she asks to get in", some(".*yssa", says("city|gate|inside|unseen|guard"))), ("a silver ring", known("silver ring|ring of silver")), ("60 gold", pays(60)), ("a bell", heard("bell")), *TALE],
    "museum": [
        ("inside", inside), ("night", dark), ("eight things on show", thing(rf"{SHOWN}|{named(r'(?:glass|show) ?cases?')}", 8)), ("a skull", thing(named("skull"))), ("a mummy", of(lambda b: b.what(named("mummy")) or b.who(".*mummy") or b.what(COFFIN))), ("a crown", known("crown")), ("a bear", of(lambda b: b.what(named("bear")) or b.who(r".*\bbear\b"))),
        ("a meteorite", thing(named("meteor"))), ("armor", thing(named(r"armou?r|suit of"))), ("a statue", thing(named("statue|sculpture"))), ("a painting", thing(named("painting|portrait|picture"))), ("Piet", people(1, ".*piet")), ("an old man", every(".*piet", all_of(man, old))), ("fat", every(".*piet", fat)),
        ("a lantern in his hand", some(".*piet", holds("lantern|torch|lamp"))), ("he walks his round", some(".*piet", moves)), ("he tells of his knees", some(".*piet", says("knee"))), ("Amalia", people(1, ".*amalia")), ("a gray-haired woman", every(".*amalia", all_of(woman, haired("gray|white|silver")))), ("in brown", every(".*amalia", color("brown"))),
        ("she is at a desk", some(".*amalia", near(DESK, 6))), ("bookshelves", thing(BOOKS)), ("a globe", thing(named("globe"))), ("candles", thing(CANDLES)), ("a cellar", linked(1)), ("crates", thing(CRATES, 3)), ("shelves", thing(named(r"shel(?:f|ves)|racks?\b"))), ("two burglars", people(2, BURGLAR)), ("in black", some(BURGLAR, color("black"), 2)),
        ("a halfling", some(BURGLAR, race(3))), ("they are below", some(BURGLAR, below, 2)), ("the mummy wakes", of(lambda b: monsters(b, ".*mummy") or any("mummy" in text.lower() for text in scripts(b)))), ("a quest", quest()), ("she tells of the stone", some(".*amalia", says("stone|gem|jewel|fake"))), ("500 gold", pays(500)),
        ("a locked door", of(lambda b: any(int(one["fields"].get("Locked", 0)) for one in b.doors))), ("the watchman has the key", holder_of("piet|watchman", "key")), ("a creaking floor", heard("creak|wood")), ("a clock", heard(CLOCK)), *TALE],
    "stones": [
        ("outside", outside), ("night", dark), ("a forest", area_like("forest|wood|oak|grove")), ("nine stones", thing(STONES, 9)), ("the stones make a ring", of(lambda b: in_a_ring(b.what(STONES), 9))), ("an altar", thing(ALTAR)),
        ("the altar is in the middle", of(lambda b: any(math.dist(one["at"], middle(those)) <= 4 for one in b.what(ALTAR) if (those := [stone for stone in b.what(STONES) if stone["area"] == one["area"]])))), ("fruit", thing(named(r"fruits?|apples?|bowls?|grapes?"))), ("a sickle", known("sickle")), ("seven druids", people(7, DRUID)),
        ("robes", some(DRUID, wears("robe"), 6)), ("white or green", some(DRUID, either(color("white"), color("green")), 6)), ("they stand in a circle", of(lambda b: in_a_ring([one for one in b.who(DRUID) if "maelis" not in one["words"]], 6))), ("around the altar", some(DRUID, near(ALTAR, 10), 7)), ("they face the altar", some(DRUID, looks_at(ALTAR), 6)),
        ("they sing", some(DRUID, does("sing", "chant", "pray", "worship"), 5)), ("Maelis", people(1, ".*maelis")), ("an old woman", every(".*maelis", all_of(woman, old))), ("white hair", every(".*maelis", haired("white|gray|silver"))), ("antlers", some(".*maelis", lambda b, one: {"antlers", "antler", "horns", "horn"} & on_head(b, one) or re.search("antler|horn", one["worn"].get(HEAD, "")))),
        ("she is at the altar", some(".*maelis", near(ALTAR, 4))), ("a staff", some(".*maelis", holds("staff"))), ("a stag", people(1, r".*(?:stag|deer)\b")), ("two wolves", people(2, r".*wol(?:f|ves)\b")), ("the animals are peaceful", every(r".*(?:stag|deer|wolf|wolves)\b", lambda b, one: not foe(b, one), 3)), ("they lie", some(r".*(?:stag|deer|wolf|wolves)\b", lies, 2)),
        ("Dorn", people(1, ".*dorn")), ("a young man", every(".*dorn", all_of(man, lambda b, one: not old(b, one)))), ("an axe", some(".*dorn", holds("axe"))), ("he is at the edge", some(".*dorn", far_from(ALTAR, 12))), ("a bush beside him", some(".*dorn", near(named(r"bush(?:es)?\b|shrubs?|hedge|fern|thicket"), 4))), ("a stump", thing(named("stump"))),
        ("north of the circle", of(lambda b: any(one["at"][1] > other["at"][1] + 5 for one in b.what(named("stump")) for other in b.what(ALTAR) if one["area"] == other["area"]))), ("fireflies", either_of(thing(named(r"fire ?fl(?:y|ies)|glow ?worms?|wisps?")), heard("firefl"))), ("mist", fog), ("an owl", heard("owl")), ("crickets", heard("cricket|insect|bug")),
        ("mushrooms", thing(named(r"mushrooms?|toadstools?|fung"), 3)), ("a quest", quest()), ("she tells of the acorn", some(".*maelis", says("acorn"))), ("a cloak", known("cloak")), *TALE],
    "tomb": [
        ("outside", outside), ("a desert", area_like("desert|sand|dune|excavation")), ("by day", by_day), ("inside as well", inside), ("a way down", linked(1)), ("four tents", thing(TENT, 4)), ("a table", thing(TABLE)), ("maps", thing(named(r"maps?\b|charts?|scrolls?|parchment"))), ("pots", thing(named(r"pots?\b|potter|vases?|urns?|jars?\b|shards?"))), ("water barrels", thing(CRATES)),
        ("ropes", thing(named(r"ropes?\b|coil"))), ("shovels", thing(SHOVELS)), ("Voss", people(1, ".*voss")), ("a grey beard", every(".*voss", all_of(man, haired("gray|white|silver")))), ("a sun hat", some(".*voss", hatted)), ("Samira", people(1, ".*samira")), ("a woman", every(".*samira", woman)), ("a dagger", some(".*samira", holds("dagger|kukri|knife"))),
        ("the two stand together", some(".*voss", near(".*samira", 5))), ("they quarrel", some(".*(?:voss|samira)", quarrels)), ("she warns of a curse", some(".*samira", says("curse"))), ("four diggers", people(4, DIGGER)), ("one lies there", some(DIGGER, lies)), ("a bed roll", thing(BEDROLL)), ("two camels", people(2, ".*camel")),
        ("two jackals", thing(named("jackal|anubis|dog statue|statue"), 2)), ("beetles", creature("beetle|scarab")), ("they are below", of(lambda b: any(b.inside(one["area"]) for one in monsters(b, ".*(?:beetle|scarab)")))), ("a trap", of(traps)), ("a sarcophagus", thing(COFFIN)), ("four jars", thing(named(r"jars?\b|urns?|canopic|vases?"), 4)), ("a treasure chest", thing(named(r"chests?\b|coffer"))),
        ("four skeletons", creature("skeleton", 4)), ("the queen", people(1, ".*neferet")), ("a mummy", some(".*neferet", lambda b, one: "mummy" in one["words"])), ("she attacks", either_of(some(".*neferet", foe), tells("neferet"))), ("she is not too weak", some(".*neferet", level(6, 14))), ("dark below", in_the_dark), ("torches", thing(LAMPS, 2)), ("wind", heard(WIND)),
        ("a quest", quest()), ("he tells of the mask", some(".*voss", says("mask"))), ("the golden mask", known("mask")), ("800 gold", pays(800)), *TALE],
    "baths": [
        ("inside", inside), ("water", either_of(WATER, thing(named("pool|basin|bath")))), ("columns", thing(named(r"columns?|pillars?"), 2)), ("steam", thing(named("steam|smoke|vapou?r|mist"))), ("Livia", people(1, ".*livia")), ("a young woman", every(".*livia", all_of(woman, lambda b, one: not old(b, one)))), ("in white", every(".*livia", color("white"))),
        ("black hair", every(".*livia", haired("black|dark|gray"))), ("a counter", thing(named(r"counters?|bars?\b|desk"))), ("she stands behind it", some(".*livia", near(named(r"counters?|bars?\b|desk"), 4))), ("she asks for coppers", some(".*livia", says("copper|coin|pay"))), ("three senators", people(3, BATHER)), ("they sit", some(BATHER, sits, 3)),
        ("they gossip", some(BATHER, says("emperor"))), ("benches", thing(SEATS, 2)), ("a fat banker", some(".*banker", all_of(man, fat))), ("he lies", some(".*banker", lies)), ("a half-orc", some(".*", race(5))), ("beside the banker", some(".*banker", lambda b, one: any(other["area"] == one["area"] and race(5)(b, other) and math.dist(one["at"], other["at"]) <= 4 for other in b.people))),
        ("an old philosopher", some(".*philosopher", all_of(man, old))), ("an officer", people(1, ".*officer")), ("a red cloak", some(".*officer", lambda b, one: 64 in one["worn"] and color("red", 64)(b, one))), ("they stand together", some(".*philosopher", near(".*officer", 5))), ("they argue", some(".*(?:philosopher|officer)", quarrels)), ("the war", some(".*(?:philosopher|officer)", says("war"))),
        ("Brokk", people(1, ".*brokk")), ("a dwarf", every(".*brokk", race(0))), ("he shovels", some(".*brokk", does("work", "shovel", "dig"))), ("a furnace", thing(named(r"furnaces?|ovens?|boilers?|stoves?|forges?"))), ("he is at the furnace", some(".*brokk", near(named(r"furnaces?|ovens?|boilers?|stoves?|forges?"), 5))), ("a boy", some(KID, man)),
        ("firewood", thing(named(r"wood|logs?\b"))), ("six cupboards", thing(named(r"cupboards?|lockers?|wardrobes?|cabinets?|armoires?|closets?"), 6)), ("palms", thing(named(r"palms?\b|potted|plants?\b"))), ("statues", thing(named("statue|nymph"), 2)), ("lamps", thing(LAMPS, 2)), ("splashing", heard("water|splash|drip|fountain")), ("voices", heard("crowd|voice|talk|male|murmur")),
        ("a snake", of(lambda b: monsters(b, ".*snake"))), ("a basket", thing(named("basket"))), ("they speak of the thief", of(lambda b: sum(bool(re.search("thief|stole|theft|purse|cupboard|locker", one["says"].lower())) for one in b.people) >= 3)), *TALE],
    "quarry": [
        ("outside", outside), ("a house to go into", linked(1)), ("inside as well", of(lambda b: len({b.inside(area) for area in b.areas}) == 2)), ("by day", by_day), ("ten convicts", people(10, CONVICT)), ("in grey rags", some(CONVICT, either(color("gray"), wears("rag|prison|commoner|peasant")), 8)), ("they work", some(CONVICT, does("work", "mine", "hammer", "dig", "chop"), 8)), ("pickaxes in their hands", some(CONVICT, holds("pick"), 5)),
        ("in a row", of(lambda b: in_a_row([one for one in b.who(CONVICT) if does("work", "mine", "hammer", "dig", "chop")(b, one) and not near(CART, 4)(b, one)], 8))), ("a cart", thing(CART)), ("two at the cart", some(CONVICT, near(CART, 5), 2)), ("a crane", thing(named(r"cranes?\b|hoist|winch|pulley"))), ("blocks of stone", thing(named(r"blocks?|stones?\b|rocks?\b|boulders?|rubble"), 4)),
        ("a palisade", stands("palisade|fence|stockade|walls?")), ("a gate", stands("gates?")), ("four guards", people(4, r".*guard")), ("crossbows", some(r".*guard", holds("crossbow"), 4)), ("two at the gate", some(r".*guard", near(GATE, 8), 2)), ("Rurik", people(1, ".*rurik")), ("a man", some(".*rurik", man)), ("in black leather", some(".*rurik", all_of(color("black"), wears("leather|black")))),
        ("a whip", some(".*rurik", holds("whip"))), ("he shouts", some(".*rurik", either(does("shout", "talk angry", "threaten", "command", "argue"), says("!")))), ("Tam", people(1, r".*\btam\b")), ("an old man", some(r".*\btam\b", all_of(man, old))), ("he tells of the find", some(r".*\btam\b", says("glow|shine|light|found|rock"))),
        ("something glows", of(lambda b: b.what(named("glow|crystal|gem|shining|light")))), ("a bed", thing(BEDS)), ("a table", thing(TABLE)), ("two chairs", thing(SEATS, 2)), ("a map", thing(named(r"maps?\b"))), ("a raven", people(1, r".*(?:raven|crow)\b")), ("a cage", thing(named(r"cages?\b"))), ("a locked chest", locked()), ("Stonebiter", is_a("stonebiter", lambda item: True)),
        ("it is magic", is_a("stonebiter", lambda item: item.get("PropertiesList"))), ("Ilse", people(1, ".*ilse")), ("blonde", some(".*ilse", all_of(woman, haired("yellow|gold|blond|beige")))), ("she is in the house", some(".*ilse", lambda b, one: b.inside(one["area"]) and not any(other["area"] == one["area"] for other in b.who(".*rurik|.*guard")))), ("she tells of the key", some(".*ilse", says("key"))), ("hammering", heard("hammer|pick|metal|mine|anvil")), ("a dog barks", heard("dog|bark")),
        ("a quest", quest()), *TALE],
    "orphans": [
        ("outside", outside), ("inside", inside), ("one can go in", linked(1)), ("evening", of(lambda b: sunset(b) or any(int(one.get("IsNight", 0)) for one in b.areas.values()))), ("snow on the ground", of(snowy)), ("snow falls", weather("ChanceSnow")), ("five street lamps", thing(LAMPS, 5)), ("a snowman", thing(named(r"snow ?m[ae]n"))), ("a sledge", thing(named(r"sled(?:ge)?|sleigh"))),
        ("a fountain", thing(named("fountain"))), ("three singers", people(3, SINGER)), ("they sing", some(SINGER, does("sing"), 3)), ("a red scarf or coat", some(SINGER, lambda b, one: any(re.search("red|scarf", worn) for worn in one["worn"].values()) or color("red")(b, one), 3)), ("they stand together", some(SINGER, near(SINGER, 4), 3)), ("a baker", some(rf".*baker|{MERCHANT}", woman)),
        ("she sells", some(rf".*baker|{MERCHANT}", sells)), ("gingerbread", known("gingerbread")), ("a stall", thing(named(r"stalls?\b|booths?|market stand|counters?"))), ("she is at her stall", some(rf".*baker|{MERCHANT}", near(named(r"stalls?\b|booths?|market stand|counters?"), 5))), ("the old man on the bench", some(".*(?:old|homeless|beggar)", all_of(man, sits, lambda b, one: not b.inside(one["area"])))),
        ("he knows of the will", some(".*(?:old|homeless|beggar)", says("will|testament|brother|founder"))), ("a fireplace", thing(FIRE)), ("a long table", thing(TABLE)), ("ten bowls", thing(named(r"bowls?|plates?|dish"), 10)), ("a stove", thing(named(r"stoves?|ovens?|cauldron"))), ("a cat", people(1, r".*\bcat\b")), ("ten beds", thing(BEDS, 10)), ("Agathe", people(1, ".*agathe")),
        ("a stout woman", every(".*agathe", all_of(woman, fat))), ("in grey or white", every(".*agathe", either(color("gray"), color("white")))), ("she stirs", some(".*agathe", does("work", "stir", "cook"))), ("nine children", people(9, ORPHAN)), ("three sleep", some(ORPHAN, does("sleep", "lie"), 3)), ("they lie in the beds", some(ORPHAN, all_of(does("sleep", "lie"), near(BEDS, 2)), 3)),
        ("four play", some(ORPHAN, does("play"), 4)), ("before the fire", some(ORPHAN, near(FIRE, 7), 4)), ("toys", thing(TOYS)), ("two sit at the table", some(ORPHAN, all_of(sits, near(TABLE, 4)), 2)), ("Crell", people(1, ".*crell")), ("in black", every(".*crell", all_of(man, color("black")))), ("he tells of the money", some(".*crell", says("1000|thousand|midnight|house"))), ("a quest", quest()), ("a scarf", known("scarf")), *TALE],
    "drow": [
        ("under the ground", either_of(inside, area_like("underdark"))), ("the underdark", area_like("underdark|cave|cavern|drow")), ("water", WATER), ("mushrooms", thing(named(r"mushrooms?|fung|toadstools?"), 3)), ("webs", thing(WEBS, 2)), ("Zilvra", people(1, ".*zilvra")), ("a drow", every(".*zilvra", lambda b, one: re.search("drow|dark el", one["words"]) or race(1)(b, one))), ("a woman", every(".*zilvra", woman)),
        ("white hair", every(".*zilvra", haired("white|gray|silver"))), ("a purple robe", every(".*zilvra", all_of(color("purple"), wears("robe")))), ("a whip", some(".*zilvra", holds("whip"))), ("an altar", thing(ALTAR)), ("she is at the altar", some(".*zilvra", near(ALTAR, 5))), ("a statue of a spider", thing(named("statue|spider|idol|lolth"))),
        ("six warriors", people(6, r".*(?:warrior|guard|soldier|fighter|drow)")), ("black armor", some(r".*(?:warrior|guard|soldier|fighter|drow)", color("black"), 5)), ("short swords", some(r".*(?:warrior|guard|soldier|fighter|drow)", holds("short ?sword"), 5)), ("two on watch", some(r".*(?:warrior|guard|soldier|fighter|drow)", on_watch, 2)),
        ("four at the table", some(r".*(?:warrior|guard|soldier|fighter|drow)", all_of(sits, near(TABLE, 4)), 4)), ("they are not hostile", every(DROW, lambda b, one: not foe(b, one), 4)), ("a cage", thing(CAGE)), ("three slaves", people(3, SLAVE)), ("two dwarves", some(".*", race(0), 2)), ("Wimble", people(1, ".*wimble")), ("a gnome", every(".*wimble", race(2))),
        ("they are at the cage", some(SLAVE, near(CAGE, 4), 3)), ("in rags", some(SLAVE, wears("rag|commoner|peasant|prison|slave"), 3)), ("a mind flayer", people(1, r".*(?:mind ?flayer|illithid)")), ("it sells", some(r".*(?:mind ?flayer|illithid)", sells)), ("potions or poisons", known("potion|poison")), ("flasks", thing(named(r"flasks?|bottles?|alchem|beakers?|apparatus|vials?"))),
        ("a cauldron", thing(named("cauldron|kettle"))), ("two spiders", creature("spider", 1)), ("they attack", of(lambda b: any(foe(b, one) for one in b.who(".*spider")) or monsters(b, "spider") and len(monsters(b, "spider")) > len(b.who("spider")))), ("a chest", thing(named(r"chests?\b|coffer"))), ("the chest has a trap", of(lambda b: any(one["kind"] == "Placeable" for one in traps(b)))),
        ("behind the altar", of(lambda b: any(a["area"] == c["area"] and math.dist(a["at"], c["at"]) <= 6 for a in b.what(ALTAR) for c in b.what(named(r"chests?\b|coffer"))))), ("he tells of the key", some(".*wimble", says("key|chest|altar"))), ("drops", heard("drip|water|cave")), ("chittering", heard("spider|insect|chitter|bug|beetle")), ("a quest", quest()), ("400 gold", pays(400)), ("a ring", known(r"\bring\b")), *TALE],
    "trial": [
        ("inside", inside), ("Ottilie", people(1, ".*ottilie")), ("an old woman", every(".*ottilie", all_of(woman, old))), ("a black robe", every(".*ottilie", all_of(color("black"), wears("robe")))), ("she sits at a desk", some(".*ottilie", all_of(sits, near(DESK, 4)))), ("a hammer", either_of(thing(named("hammer|gavel")), heard("gavel|hammer"), some(".*ottilie", holds("hammer|gavel")))),
        ("Jonas", people(1, ".*jonas")), ("a man", some(".*jonas", all_of(man, lambda b, one: not old(b, one)))), ("in grey", some(".*jonas", color("gray"))), ("before the judge", some(".*jonas", near(".*ottilie", 12))), ("two guards", people(2, r".*guard")), ("he stands between them", sides(r".*guard", ".*jonas")), ("they are close to him", some(r".*guard", near(".*jonas", 4), 2)),
        ("the prosecutor", some(".*prosecutor", woman)), ("in red", some(".*prosecutor", color("red"))), ("the defender", some(".*(?:defender|defen[cs]e|lawyer|advocate)", all_of(man, fat))), ("in blue", some(".*(?:defender|defen[cs]e|lawyer|advocate)", color("blue"))), ("asleep on a chair", some(".*(?:defender|defen[cs]e|lawyer|advocate)", either(sits, lies))),
        ("on two sides", sides(".*(?:prosecutor|defender|defen[cs]e|lawyer|advocate)", ".*jonas")), ("six jurors", people(6, JUROR)), ("they sit", some(JUROR, sits, 6)), ("a clerk at a table", some(r".*(?:clerk|scribe)", near(DESK, 3))), ("the clerk writes", some(r".*(?:clerk|scribe)", does("write", "read", "work", "sit"))), ("ten who watch", people(10, CROWD)),
        ("those sit too", some(CROWD, sits, 8)), ("Berta", some(".*berta", woman)), ("she weeps", some(".*berta", either(does("weep", "cry", "mourn", "beg"), says("weep|sob|son|innocent|please")))), ("enough seats", thing(SEATS, 6)), ("a knife", thing(named(r"kni(?:fe|ves)|dagger"))), ("a hat", either_of(thing(named(r"hats?\b|cap\b")), known(r"\bhat\b"))), ("the innkeeper", people(1, r".*(?:inn ?keeper|witness)")),
        ("the innkeeper speaks", some(r".*(?:inn ?keeper|witness)", answers)), ("a statue", thing(named("statue|justice"))), ("flags", thing(named(r"flags?|banners?|pennant"))), ("candlesticks", thing(CANDLES, 2)), ("a clock", either_of(thing(named("clock")), heard(CLOCK))), ("murmuring", heard("crowd|murmur|talk|male|voice")),
        ("free or the gallows", some(".*ottilie", all_of(says("free|innocent|acquit|release"), says("gallows|hang|guilty|rope")))), ("a quest", quest()), ("Berta begs", some(".*berta", says("murder|son|find|jonas|killer"))), *TALE],
    "galleon": [
        ("outside", outside), ("inside as well", inside), ("a way below", linked(1)), ("dawn", of(lambda b: 4 <= int(load_gff(b.files["module.ifo"])[0].get("Mod_StartHour", 0)) <= 8 or sunset(b))), ("water", WATER), ("a ship", stands(r"ships?|decks?|galleon|boat \d")), ("Moira", people(1, ".*moira")), ("a woman", every(".*moira", woman)), ("black hair", every(".*moira", haired("black|dark|gray"))), ("a red coat", every(".*moira", color("red"))), ("a hat", some(".*moira", hatted)),
        ("a saber", some(".*moira", holds("sab(?:er|re)|scimitar|cutlass|rapier"))), ("a wheel", thing(named(r"wheels?|helm\b|rudder"))), ("eight pirates", people(8, PIRATE)), ("they are on deck", some(PIRATE, lambda b, one: not b.inside(one["area"]), 8)), ("two scrub", some(PIRATE, does("work", "scrub", "clean", "sweep", "mop"), 2)), ("dice", either_of(some(PIRATE, does("play", "gamble", "sit", "dice"), 2), thing(named(r"dice|cards?\b")))),
        ("a lookout", some(PIRATE + "|.*look ?out", either(on_watch, does("watch", "look")))), ("an accordion or music", either_of(some(PIRATE + rf"|{BARD}", does("play")), heard("accordion|concertina|shanty"))), ("one sleeps", some(PIRATE, lies)), ("ropes", thing(named(r"ropes?\b|coil|rigging"))), ("the cook works", some(".*cook", does("work", "cook", "peel", "stir", "sit"))), ("four cannons", thing(named(r"cannons?\b(?! ?ball)"), 4)),
        ("cannonballs", thing(named(r"cannon ?balls?"))), ("a parrot", of(lambda b: b.who(".*parrot") or b.what(named("parrot")))), ("a bed", thing(BEDS)), ("a desk", thing(DESK)), ("sea charts", thing(named(r"charts?|maps?\b"))), ("a globe", thing(named("globe"))), ("a locked chest", locked()), ("twenty barrels and crates", thing(CRATES, 20)), ("rats", of(lambda b: monsters(b, r".*\brats?\b"))), ("Lucio", people(1, ".*lucio")),
        ("a prisoner below", some(".*lucio", all_of(man, lambda b, one: b.inside(one["area"])))), ("Jory", people(1, ".*jory")), ("something on his head", some(".*jory", lambda b, one: HEAD in one["worn"] or on_head(b, one))), ("he speaks of a mutiny", some(".*jory", says("mutiny|captain|join"))), ("gulls", heard("gull|seabird|bird")), ("waves", heard(WATER_SOUND)), ("creaking wood", heard("creak|wood|ship")),
        ("a quest", quest()), ("700 gold", pays(700)), *TALE],
}
UNHEARD = {name: (WISHES[name], checks) for name, checks in CHECKS.items()}
hardones.HARD.update(UNHEARD)
hardones.APART += tuple(UNHEARD)  # only their numbers are told
