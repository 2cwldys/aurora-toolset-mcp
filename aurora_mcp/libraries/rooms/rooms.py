"""Rooms and the ways between them, planned from words: caves, crypts, mines, sewers, castles and houses, also caverns of the Underdark and clearings in a wood.

Sizes, numbers and loops follow the game's own areas: half of the chambers of a cave are tiny, one or two are large, and two of three are dead ends. Many plans are drawn up, and the
best one is taken. The same words give the same plan again; "plan 2" gives another one."""
import copy
import heapq
import itertools
import json
import math
import random
import re
import zlib
from typing import NamedTuple

import demands
import furniture
import flooding
import gorges
import interiors
import leftright
import madeof
import measures
import phrases
import roomsense
import terrain
import tilebook
import tilesense
from land import AROUND, SIDE_NAMES, SIDES, edge, shape, turned

NUMBERS = {word: n for n, word in enumerate("no one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
# rooms that get their furniture by their name, see interiors.py, in whatever tileset they lie
KINDS = re.compile(r"\b(dining ?(?:halls?|rooms?)|(?:banquet(?:ing)?|feast(?:ing)?|mess|great|mead|grand) ?halls?|refector(?:y|ies)|throne ?(?:rooms?|halls?)|audience ?(?:rooms?|halls?|chambers?)|court ?rooms?|kitchens?"
                   r"|(?:guest|sick|bed|sleeping) ?(?:rooms?|chambers?)|dormitor(?:y|ies)|infirmar(?:y|ies)|librar(?:y|ies)|archives?|scriptorium|studys?|studies|offices?|barracks|guard ?(?:rooms?|houses?)|armou?r(?:y|ies)|arsenals?"
                   r"|smith(?:y|ies)|(?<!with a )(?<!and a )(?<!, a )(?<!by a )(?<!at a )(?<!the )forges?(?=\s+(?:with|where|in\s+which|run\s+by)\b)|temples?|chapels?|church(?:es)?|shrines?|sanctuar(?:y|ies)|sanctum|cathedral|crypts?|tombs?|treasur(?:y|ies|e ?(?:rooms?|vaults?|chambers?|halls?))|vaults?|laborator(?:y|ies)|labs?|observator(?:y|ies)|taverns?|pubs?"
                   r"|(?:tap|bar|common) ?rooms?|shops?|stores?|storages?(?: ?rooms?)?|store ?rooms?|cellars?|(?:hay ?)?lofts?|warehouses?|pantr(?:y|ies)|larders?|attics?|(?:council|meeting|war|map) ?(?:rooms?|chambers?|halls?)|class ?rooms?|lecture ?(?:rooms?|halls?)|theat(?:er|re)s?|auditoriums?|brewer(?:y|ies)|brew ?houses?|bath(?:ing)? ?(?:houses?|halls?|rooms?|chambers?)|distiller(?:y|ies)|tasting ?rooms?|cabins?|galleys?|cargo ?(?:holds?|rooms?)"
                   r"|entrance ?(?:halls?|rooms?)|lobb(?:y|ies)|foyers?|vestibules?|galler(?:y|ies)|museums?|(?:music|drawing|living|sitting|ball) ?rooms?|parlou?rs?|salons?|workshops?|stables?|barns?|jails?|prisons?|torture ?(?:rooms?|chambers?))\b")
PEOPLE = re.compile(r"\b(kings?|queens?|prince(?:ss)?e?s?|lords?|lady|ladies|nobles?|noble(?:wo)?m[ae]n|dukes?|barons?|knights?|guards?|soldiers?|captains?|servants?|maids?|butlers?|cooks?|priests?|priestess(?:es)?|monks?|nuns?|merchants?|traders?"
                    r"|inn ?keepers?|bar ?(?:tenders?|keepers?|maids?)|patrons?|guests?|jesters?|bards?|musicians?|dancers?|blacksmiths?|wizards?|mages?|witch(?:es)?|sorcerers?|farmers?|peasants?|villagers?|commoners?|beggars?|children|child|boys?|girls?|wom[ae]n"
                    r"|courtiers?|heralds?|stewards?|attendants?|pilgrims?|acolytes?|clerics?|healers?|nurses?|cultists?|druids?|scribes?|scholars?|students?|teachers?|librarians?|elders?|squires?|archers?|warriors?|mercenar(?:y|ies)"
                    r"|sailors?|pirates?|smugglers?|miners?|workers?|labou?rers?|carpenters?|fisherm[ae]n|hunters?|scouts?|customers?|travell?ers?|visitors?|strangers?|slaves?|minstrels?|singers?|waitress(?:es)?|gnolls?|ghouls?|ghosts?"
                    r"|m[ae]n|people|persons?|npcs?|prisoners?|thie(?:f|ves)|bandits?|assassins?|goblins?|orcs?|kobolds?|ogres?|trolls?|skeletons?|zombies?|vampires?|dragons?|spiders?|wolves|wolf|bears?|rats?|dogs?|cats?|horses?|creatures?|monsters?|adventurers?)\b")
CAMP = re.compile(r"\b(camps?|encampments?|hide ?outs?)\b")  # what one of the rooms can be. "A goblin camp" is all of them, so these are no KINDS
PIER = re.compile(r"\b(?:piers?|jett(?:y|ies)|quays?|whar(?:fs?|ves)|docks?)\b")  # what leads out into the water, and what only a few tilesets have
BY = r"\b(?:(?:right |close |just )?(?:by|at|near|beside|next to|along|around|before|behind|beyond|over|above|on)|in front of|on the (?:shores?|banks?|edges?) of|overlooking)\s+(?:(?:an?|the|some|its)\s+)?(?:[a-z-]+\s+){0,2}?"
# how many corners such a room has when it is small, when nobody says how large it is, and when it is large
USUAL = ((re.compile(r"(?<!entrance )halls?$|theat|auditor|throne|audience|temple|chapel|church|cathedral|ball"), ((2, 4), (4, 6, 6), (6, 9))),
         (re.compile(r"bed|guest|sleep|cabin|stud|office|pantr|larder|closet|sick|attic|foyer|vestibule|lab"), ((1,), (1,), (2,))), (KINDS, ((1,), (1, 2), (4,))))
# which grounds suit a room, by what their makers call them, the best first
SUITS = ((re.compile(r"class|lecture|theat|auditor|cabin|stud|office|librar|archive|council|meeting|map|war|parlou?r|salon|music|ball|drawing|galler|museum|foyer|lobb|vestibule|entrance|bed|sleep|treasur|court"), ("rich", "livingroom")),
         (re.compile(r"smith|armou?r|arsenal|barrack|guard|kitchen|lab|observator|warehouse|stable|barn|workshop"), ("stone", "kitchen", "storage")), (re.compile(r"tavern|pub|bar|common|tap"), ("inn",)))
NUMBERS |= {"thirty": 30, "forty": 40, "a": 1, "an": 1, "single": 1, "couple": 2, "pair": 2, "few": 3, "several": 4, "some": 3, "many": 9, "another": 1}
ROOM = re.compile(r"\b(rooms?|chambers?|caves?|caverns?|halls?|cells?|niches?|grottoe?s?|dens?|lairs?|vaults?|tombs?|crypts?|clearings?|islands?|platforms?|bedrooms?|kitchens?|cellars?|closets?|parlou?rs?"
                  r"|librar(?:y|ies)|jails?|prisons?|studys?|studies|shops?|taprooms?|storerooms?|storages?|barracks|armou?r(?:y|ies)|burrows?|pods?|living ?rooms?|pantr(?:y|ies)|dormitor(?:y|ies)|workshops?"
                  r"|glades?|meadows?|hollows?|squares?|plazas?|courtyards?|yards?|streets?|alleys?)\b")
A_THING = re.compile(r"(?:(?:an?|the|some|many|several|more|\d+|two|three|four|five|six|seven|eight|nine|ten|twelve)\s+\w|(?:(?!(?:from|to|per|as|is|are|no|not|of|with|in|at|on)\b)[a-z'’-]+\s+){0,2}[a-z'’-]+(?:s|folk|men)$)", re.I)  # stands somewhere, as "level 3 to 8" does not
THE_HALL = re.compile(r"(?:(?:an?|the|one|its)\s+)?(?:(?!of\b)[a-z-]+\s+){0,2}hall\b(?!\s+of\b)", re.I)  # the hall of a temple is where its altar stands: with a temple beside it there were two
WHOLE = re.compile(r"\b(caves?|caverns?|mines?|crypts?|tombs?|dungeons?|houses?|home|cottage|farm(?:house)?|hut|castle|keep|palace|sewers?|temple|hideout|inn|tavern|pub|tower|ruins?|underdark|forest|woods?|area|interior|barrows?|jail|prison|city|town|village|shop|store|smithy|fort(?:ress)?|manor|monastery|guild ?(?:house|hall)?|lair|ship)\b")
LEVEL = re.compile(r"\b(cellars?|basement|attic|level|floor|storey)\b")  # the same when something follows: "a cellar with two storage rooms"
SMALL, LARGE = re.compile(r"\b(tiny|small|little|narrow|niches?|cells?|closets?|burrows?|pods?)\b"), re.compile(r"\b(large|big|great|huge|vast|wide|grand|enormous|halls?|throne|lairs?|biggest|largest)\b")
HARBOR = r"harbou?rs?|docks?|quays?|quaysides?|whar(?:fs?|ves)|piers?|jett(?:y|ies)|waterfronts?"  # where ships lie there is water, whoever says no more than that
COAST = re.compile(r"\b(?:coasts?|coast ?lines?|shore ?lines?|sea ?(?:side|shore)|beach(?:es)?|shores?(?! of (?:the |an? )?(?:[a-z]+ )?(?:lake|pond|river|pool))|(?<!of )(?:sea|ocean)(?! (?:caves?|chests?|captains?|monsters?|serpents?|shells?|food|weed|gulls?|birds?)\b))\b")  # outdoors: water along a whole side, and a shore before it
SQUARE = re.compile(r"\b(?:squares?|market ?places?|plazas?|fair ?grounds?)\b")  # outdoors: ground on which people meet
SETTLED = re.compile(r"\b(?:villages?|hamlets?|settlements?|towns?)\b")  # outdoors: houses around one green
CROWD = re.compile(r"\b(?:stalls?|markets?|crowds?|fairs?|festivals?|bazaars?)\b")
YARD = re.compile(r"\b(?:smith(?:y|ies)|blacksmiths?|forges?)\b")  # what works under the open sky, and what no tileset for outside has a building for
# outdoors: what is drawn over the ground, and how the makers of tilesets call it
LED = {"stream": (re.compile(r"\b(?:streams?|brooks?|creeks?|rivulets?)\b"), ("stream", "brook", "creek")), "road": (re.compile(r"\b(?:cross ?roads?|roads?|streets?|(?:foot)?paths?|trails?|lanes?|highways?)\b"), ("road", "street", "path"))}
_BEFORE, _BRIDGE, _STREAM = r"\b(?:(?:with|and|an?|the|one|two|three|old|small|little|narrow|broad|stone|wooden|rope|rickety|quiet|clear|cold) )*", r"(?:foot)?bridges?\b", LED["stream"][0].pattern[2:]
OVER_A_STREAM = re.compile(rf"{_BEFORE}{_BRIDGE}(?: (?:that|which|leads?|leading|goes|runs|and))* (?:over|across|cross(?:es|ing)) {_BEFORE[2:]}{_STREAM}|{_BEFORE}{_STREAM} (?:with|under|below|crossed by) {_BEFORE[2:]}{_BRIDGE}")
FILL = re.compile(r"\b(?:an?|the|that|which|and|its?|it|one|two|some|runs?|running|leads?|leading|goes|going|pass(?:es|ing)?|winds?|winding|flows?|flowing|cross(?:es|ing)?|through|across|over|along|around|into|out|of|to|from|at|in|on|by|near|past|between"
                  r"|middle|cent(?:er|re)|village|town|hamlet|forest|woods?|area|small|little|narrow|wide|old|long|clear|cold|shallow|dirt|sandy|muddy|country|main|trade|(?:north|south|east|west)(?:ern)?)\b|[^a-z]")
# landscapes that a tileset has or hasn't: (what people say, what its title says then)
SCENES = ((re.compile(r"\b(?:mountains?|mountainous|alpine|highlands?)\b"), "mountain|alpine|highland"), (re.compile(r"\b(?:snowy|snow|snowed in|wintry|winter|icy|frozen)\b"), "winter|snow|froz|ice|icy"),
          (re.compile(r"\b(?:deserts?|dunes?)\b"), "desert|sand"), (re.compile(r"\b(?:swamps?|swampy|marsh(?:es|y)?|bogs?)\b"), "swamp|marsh|bog"), (re.compile(r"\b(?:jungles?|tropical)\b"), "jungle|tropic"))
# outdoors: the whole place, by what the land is like. A pass leads through it: it has two ends, and what lies on it comes one after the other
WILD = re.compile(r"\b(?:pass|valleys?|vales?|glens?|dales?|dells?|gull(?:y|ies)|defiles?|moors?|moorlands?|heaths?|wilds|wilderness|countryside|landscape|steppes?|tundra|plains?|hills|foothills|groves?|woodlands?|thickets?)\b")
THROUGH = re.compile(r"\b(?:pass(?! (?:through|by|over|along|under|near|the)\b)|gully|defile)\b")
# what the wood of a tileset is called, whatever kind of tree its maker drew
TREES = re.compile(r"(?:(?:and|some|many|few|an?|the|tall|old|dark|high|dense|thick|bare|snow ?covered|snowy|green|huge|big|large|ancient|gnarled|scattered|lone) )*(?:(?:pine|fir|oak|birch|beech|spruce|willow|elm|maple|cedar|larch|leaf|conifer) ?)?"
                   r"(?:trees?|pines?|firs?|spruces?|conifers?|oaks?|birch(?:es)?|beech(?:es)?|willows?|elms?|maples?|cedars?|larch(?:es)?|evergreens?|undergrowth|thickets?|woods?)(?: (?:all )?(?:around(?: it)?|everywhere|on (?:both|all) sides))?")
ACROSS, BESIDE = {"north": "south", "south": "north", "east": "west", "west": "east"}, {"north": "east", "east": "north", "south": "west", "west": "south"}
GAPS = {"lava": r"lava|magma|(?:lakes?|rivers?|streams?|pools?|sea|pits?) of fire",  # before the water: "a river of lava" is none. And "a hall with a big fire" has a fireplace
        "water": rf"water|lakes?|rivers?|streams?|brooks?|creeks?|canals?|ponds?|pools?|flooded|sea ?side|sea ?shore|sea|ocean|coasts?|coast ?lines?|shore ?lines?|shores?|beach(?:es)?|{HARBOR}", "chasm": r"chasms?|abyss|gorges?|ravines?|canyons?", "pit": r"pits?|holes?|drops?"}
NATURAL = re.compile(r"\b(caves?|caverns?|mines?|underdark|natural|grotto|forest|rural|jungle|tropical|beholder)\b", re.I)
# what a ground is called by its makers: what people say to a room with it
FLOORS = {"kitchen": "kitchens?", "inn": "taprooms?|taverns?|inn|bars?|pubs?|common ?rooms?", "livingroom": "living ?rooms?|parlou?rs?|sitting ?rooms?", "shop": "shops?|stores?|store ?fronts?", "jail": "jails?|prisons?|dungeons?",
          "library": "librar(?:y|ies)", "storage": "storages?|store ?rooms?|cellars?", "rich": "rich|kings?|queens?|lords?|lady|prince(?:ss)?|throne|ball ?rooms?|grand|noble|audience|banquet|dining ?halls?|feast(?:ing)?|royal", "stone": "stone|barracks|guards?|armou?r(?:y|ies)",
          "plaza": "plazas?|squares?|courtyards?"}
SLEEP = "(?:bed|guest|sleeping) ?(?:rooms?|chambers?)|dormitor(?:y|ies)"
# the same for the ready-made rooms behind a door: by what stands in them, whatever the name is
CELLS = {"livingroom": SLEEP, "bedroom": SLEEP, "resting pod": f"{SLEEP}|pods?", "inn": "(?:dining|private|meeting|back) ?rooms?|booths?", "kitchen": "kitchens?|pantr(?:y|ies)|larders?|storages?(?: rooms?)?|store ?rooms?|closets?",
         "shop": "workshops?", "storage": "storages?(?: rooms?)?|store ?rooms?|cellars?|pantr(?:y|ies)|larders?|closets?", "library": "librar(?:y|ies)|stud(?:y|ys|ies)|offices?",
         "jail": "jails?|cells?|prisons?|torture ?(?:room|chamber)s?", "cell": "jails?|cells?|prisons?", "stone": "barracks|guard ?rooms?|empty rooms?", "room": "rooms?",
         "barracks": "barracks|dormitor(?:y|ies)|guard ?rooms?", "smithy": "smith(?:y|ies)|workshops?|forges?|armou?r(?:y|ies)", "big chamber": f"(?:{LARGE.pattern[3:-3]}) ?(?:rooms?|chambers?|caverns?|caves?)?"}
FLOOR_NAMES, CELL_NAMES = (re.compile(rf"\b(?:{'|'.join(those.values())})\b(?: (?:rooms?|halls?|chambers?))?") for those in (FLOORS, CELLS))
# a house that is only called by its name has what such a house has, as far as there is space
TYPICAL = {"tavern|inn|pub": "a large taproom, a kitchen, three guest rooms, a storage room", "smithy": "a smithy, a storage room, a bedroom", "shop|store": "a shop, a workshop, a bedroom", "temple": "a chapel, a library, two bedrooms", "jail|prison": "a guard room, five cells",
           "manor|mansion|villa": "a large grand hall, a library, three bedrooms, a kitchen, a storage room",
           "castle|keep|palace": "a large grand hall, a library, barracks, three bedrooms, a kitchen, a jail", "house|home|cottage|farm(?:house)?|hut": "a living room, a kitchen, two bedrooms"}
# buildings whose name is a room, too: (their names, what else such a room is called). A crypt is none of them: its tombs are the crypt
OWN = (("tavern|inn|pub", "tap ?rooms?|bar ?rooms?|common ?rooms?|bars?|taverns?|inns?|pubs?"), ("shop|store", "shops?|stores?(?! ?rooms?)|store ?fronts?"), ("smithy", "smith(?:y|ies)|forges?"),
       ("temple", "temples?|chapels?|church(?:es)?|shrines?|sanctuar(?:y|ies)|sanctum"), ("jail|prison", "jails?|prisons?|cells?"))
OTHER_DOORS = (("jail|cell|prison", "nw_door_grate"), ("throne|rich|grand|ball|audience|banquet|dining|feast|royal", "nw_door_fancy"), ("storage|store ?room|cellar|pantry|larder|vault|treasur\\w*|armou?ry", "nw_door_strong"))
A_SIDE = r"(?:(?:north|south)\s?(?:east|west)?|east|west)"
SIDE = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}
WAY_IN = re.compile(r"\b(entrances?|ways? in|ways? out|exits?|entr(?:y|ies)|doors? outside|mouths?|stairs?(?: up| down)?|stairways?|ladders?)\b")
ENTRANCE = re.compile(r"\bentrance ?(?:halls?|rooms?|chambers?)\b")  # no way in, but the room behind it
EXIT = re.compile(r"\b(up|down|exit|stairs?|door transition|ramp|entrance|rock door|cave|doorcap|transporter)\b|^door (?!jail)", re.I)
ONWARD = re.compile(r"\b(cave|doorcap|transporter|(?<!beholder )entrance)\b", re.I)  # they lead elsewhere, not out
SIZE = re.compile(r"\b(tiny|small|little|narrow|large|big|great|huge|vast|wide|grand|enormous|biggest|largest)\b")  # a closet is small and a hall is large, but both are rooms
JUST_SIZE = re.compile(r"\b(of|them|which|is|are|being|be|the|a|an|very|and|others?|rest|ones?|two|three|four|five|six|both|some)\b")  # "one large", "two of them small"
MOST = 30  # rooms, if no number is said: a larger area has larger ones
LAKE = 45  # corners, about 70 x 70 m
TRIES, KEPT = 70, 14  # how many plans are begun, and how many finished ones are compared
MOUNTAINS = re.compile(r"(?:(?:the|some|high|tall|steep|rugged|rocky|bare|green|wooded|wild|lonely|misty|dark|snowy|snow-covered|snow-capped|icy|frozen|wintry|surrounded by|among|between)\s+)*(?P<what>mountains|hills)(?:\s+(?:all\s+)?around(?:\s+it)?)?", re.I)  # all the land is like that, and no two humps in it
LEDGE = re.compile(r"\b(ledges?|plateaus?|terraces?|cliffs?|heights?|hills?|mountains|(?:high|higher|raised) (?:ground|parts?|floors?|places?)|ramps?)\b")


JOINT = re.compile(r"\b(?:around|round|for|of|in|on|at|by|near|next to|beside|behind|between|before|under|over|above|below|along|from|to|where|who|which|that)\b")  # what follows is something else
EMPTY = phrases.EMPTY
LAYOUT = re.compile(r"\b(tracks?|rails?|carts?|bridges?|doors?|maze|labyrinth\w*|winding|twisting|linear|loops?|natural|built|passages?|corridors?|tunnels?|floor|attic|upstairs|flat|even)\b")  # how the rooms lie, and no thing in them


OWNED = re.compile(rf"\b(?:for|of) (?:[\w'-]+ ){{0,3}}?(?:{PEOPLE.pattern[3:-3]})\b|\b(?:{PEOPLE.pattern[3:-3]})['’]s?(?!\w)|\b(?:{PEOPLE.pattern[3:-3]}) (?=statues?\b)")  # "a dragon statue", "a chest for the king" and "the king's bed": he isn't there himself
STANDS_AT = re.compile(r"\b(?:on|at|behind|beside|next to|near|in front of|before|around|by) (?=\w)")
CARRIED = {"lances", "shield", "torch", "open book", "scroll", "cup", "bottle", "harp", "drum", "books"}  # furniture, or in somebody's hand: "the first has a halberd"
HARD = re.compile(r"(?:(?:for|from|up to|about|around|of|at|rising|between|and) )*(?:a )?levels?\b.*|.*\b(?:harder|easier|tougher|deadlier|(?:more|less) (?:dangerous|difficult))\b.*")
OF_ROOMS = re.compile(r"\b(?:traps?|trapped|loot|treasures?|levels?|harder|easier|dark|bright|locked)\b")  # what one says of a room, and not of somebody in it


def names_room(part):
    part = phrases.ROW.sub(" ", part)
    return bool(ROOM.search(part) or KINDS.search(part) or WHOLE.search(part))


def somebody(part):
    """Whether these words say that somebody is there"""
    return bool(PEOPLE.search(OWNED.sub(" ", part)))


def crowd(part):
    """Whether these words name several people"""
    return any(re.search(r"(?<!s)s$|(?:men|people|children)$", hit[0]) for hit in PEOPLE.finditer(OWNED.sub(" ", part)))


def about_room(part):
    """Whether these words say something about a room, and not about somebody in it: "is empty", "has two chests" """
    return bool(names_room(part) or EMPTY.search(part) or only_size(part) or WAY_IN.search(part) or OF_ROOMS.search(part) or {ask.role for ask in furniture.asked(part)} - CARRIED)


def only_size(part):
    return bool(SIZE.search(part)) and not JUST_SIZE.sub("", SIZE.sub("", part)).strip()


def is_layout(part):
    return bool(phrases.ROW.search(part) or HARD.fullmatch(part) or LAYOUT.search(part) or LEDGE.search(part) or any(re.search(rf"\b(?:{those})\b", part) for those in GAPS.values())) or only_size(part)


def number_in(text, default=1):
    """How many: "five", "a few", "3" """
    if found := re.search(r"\b(\d+)\b", text):
        return int(found[1])
    if found := re.search(r"\b(twenty|thirty) (one|two|three|four|five|six|seven|eight|nine)\b", text):
        return NUMBERS[found[1]] + NUMBERS[found[2]]
    return max((NUMBERS[w] for w in re.findall(r"[a-z]+", text) if w in NUMBERS), default=default)


EXACT = re.compile(rf"\b(?:\d+|only|just|exactly|{'|'.join(sorted({*NUMBERS} - {'no', 'a', 'an', 'few', 'several', 'some', 'many', 'another'}))})\b")
LIGHTS = ("torch", "candle", "standing light", "brazier", "campfire")  # "a torch in each room" puts none out


def wanted(ask, each=1, holds=False):
    """How many there shall be, by a furniture.Ask. A number that was said holds, as an Only: "a", "some" and "a few" say none. each: for so many tables. holds: this one is no more than it says, "a chest in each" """
    if re.search(r"\bno\b", ask.before):
        return 0
    many = min((number_in(ask.before, 0) or (4 if ask.more else 1)) * each, 99)
    return furniture.Only(many) if EXACT.search(ask.before) or holds and re.search(r"\ban?\b", ask.before) and not ask.more else many


def many(part, name):
    """How many of those: the number that stands with the name, not one with its neighbors. "three cottages around a well" has one well, "a hall for twelve knights" is one hall"""
    own = number_in(next((piece for piece in JOINT.split(part) if name and name in piece), part), None)
    return own if own is not None else number_in(part) if re.search(r"(?<!barrack)s$", name) else 1  # "bedrooms for the two daughters"


def plain(text):
    return " ".join(re.sub(r"\b\d+x\d+\b|[^a-z ]", " ", text.lower()).split())


def openings(tileset, group):
    """Where passages lead out of a feature or group, unturned: [(its column, its row, side, what crosses there)]"""
    columns, place = tileset.groups[group]["columns"], {}
    for index, number in enumerate(tileset.group_tiles[group]):
        if number >= 0:
            place[index % columns, index // columns] = number
    return [(x, y, side, what) for (x, y), number in place.items() for side, what in enumerate(tileset.edges[number]) if what and (x + SIDES[side][0], y + SIDES[side][1]) not in place]


def closed(tileset, group, solid):
    """Is it all rock from outside, so that only its openings lead into it?"""
    return all(name == solid for number in tileset.group_tiles[group] if number >= 0 for name, _ in tileset.tiles[number])


def exits(tileset, solid, kind=None):
    """The ways in and out that a tileset has, the makers' favorites first. kind: "up" or "down" for stairs"""
    used, out = tilebook.use(tileset.file), []
    if not (tileset.interior or solid in ("rock", "chasm", "chasym", "water", "black", "wall")) and not kind:  # outdoors one simply walks out, at the edge of the area
        return [e for e in tileset.entries if re.match(r"exit\b", e["path"][-1], re.I)]
    for entry in tileset.entries:
        name, group = entry["path"][-1], entry["group"]
        slots = [slot for number in tileset.group_tiles[group] if number >= 0 for slot in tileset.doors.get(number, ())]
        if not slots or not EXIT.search(name) or ONWARD.search(name) or any(name == e["path"][-1] for e in out) or len(openings(tileset, group)) > 1:
            continue
        up, down = re.search(r"\b(up|both)\b", name, re.I), re.search(r"\b(down|both)\b", name, re.I)
        if kind and not (up if kind == "up" else down):
            continue
        out.append(entry)
    small = lambda e: tileset.groups[e["group"]]["columns"] * tileset.groups[e["group"]]["rows"]
    return sorted(out, key=lambda e: (bool(re.search(r"\bdown\b", e["path"][-1], re.I)) and kind != "down", small(e) > 2, -used.get(e["group"], 0), e["path"][-1]))


def cells(tileset, solid, most=4):
    """Ready-made rooms with a door or two of their own: {what it is called: [entries, the small ones first]}. most: how many tiles they may have"""
    out = {}
    for entry in tileset.entries:
        group, name = entry["group"], entry["path"][-1]
        many, doors = tileset.groups[group]["columns"] * tileset.groups[group]["rows"], len(openings(tileset, group))
        if many <= most and not EXIT.search(name) and 1 <= doors <= 2 and closed(tileset, group, solid) and not re.match(r"old[ _]", name, re.I):
            name = plain(name)
            name = "room" if "generic" in name else " ".join(re.sub(r"\brooms?\b", "", name).split()) or name
            out.setdefault(next((known for known in CELLS if re.match(rf"{known}s?\b", name)), name), []).append((many + doors, entry["number"] or 0, entry))
    return {name: [entry for _, _, entry in sorted(found, key=lambda f: f[:2])] for name, found in out.items()}


def set_pieces(tileset, solid):
    """Round chambers that no brush can paint, only whole ones can be put down: (the name of their ground, their features), as in the caves of beholders"""
    known = {name.lower() for name in tileset.terrains}
    for entry in tileset.entries:
        ground = {name for number in tileset.group_tiles[entry["group"]] if number >= 0 for name, _ in tileset.tiles[number]} - known
        if len(ground) == 1:
            return ground.pop(), [e for e in tileset.entries if any(name not in known for number in tileset.group_tiles[e["group"]] if number >= 0 for name, _ in tileset.tiles[number])]
    return None, []


BURNS = r"(?:burn|roar|crackle|blaze|flicker)s?"
BOG = re.compile(r"\b(?:(?:an?|the|one|some|old|dark|deep|misty|foggy|murky|gloomy|wet|small|large|big|wide|great|black|foul|stinking) )*(?:swamps?|swampland|marsh(?:es|land)?|bogs?|mires?|fens?)\b(?! (?:hut|house|village|witch|plant|water|gas))")  # what it has where no tileset knows one: ponds between the trees
CASTLE_UP = re.compile(r"\bcastle (?:up)?on (?:top of )?(?:an?|the) (?:[\w-]+ )?hill\b")
A_HOUSE = re.compile(r"\b(?:towers?|watchtowers?|house|cottage|hut|cabin|lodge|inn|tavern|temple|church|chapel|shrine|castle|keep|fort|(?:wind)?mill|lighthouse|farm(?:house)?|barn|mausoleum|crypt|tomb|manor|mansion)\b")
AT_ITS_FOOT = re.compile(r"\b(?:at|by|near) (?:the|its|his) (?:foot|bottom|base)\b|\bbelow (?:it|the hill)\b")  # there the houses stand, and none on the hill
CAMP_UP = re.compile(r"\bcamp\b[^,.;]*?\b(?:up)?on (?:top of )?(?:an?|the) (?:[\w-]+ ){0,2}?hill\b", re.I)  # there it is put up on top, and else at the foot
A_FIRE = re.compile(rf"\b(?P<where>(?:where|in which) )?(?:{BURNS} )?(?:an?|one|the) (?:(?:big|large|great|huge|small|warm|open|roaring|blazing|crackling|log|cooking|merry) )?fire\b(?! ?(?:places?|pits?|wood|light|traps?|elementals?|giants?|beetles?|gods?)\b)(?: {BURNS}\b)?")


class Wish:
    """What the words ask for"""
    def __init__(self, words, tileset, tiles):
        apart, back = phrases.sealed(str(words), [(one.start, one.end) for one in demands.apart(str(words))[0]])  # what somebody says, and what is the work of one library, is one piece
        self.words, text = (" ".join(re.sub(r"\bwithout (?:an? |any )?", ", no ", said.lower().replace("-", " ")).split()) for said in (str(words), apart))
        text = flooding.taken(text, bool(terrain.wet(tileset)))[0] if tileset.interior else text  # "a flooded cellar" is a cellar, and the water comes when it is furnished
        text, measured = measures.taken(text)
        text = re.sub(r"\b(hidden|secret|concealed) (?:stores?|stash(?:es)?|cache|hoard|storage)\b(?! ?rooms?)", r"\1 storage room", text)  # nobody sells there
        text = re.sub(r"\b(?:deeper |further )?(?:in|into|through) the (?:caves?|caverns?|mines?|dungeon|house|rock)\b", " ", text)  # "a passage deeper into the cave" is no second cave
        text = re.sub(r"\b((?:[a-z]+ )?(?:cave|cavern)) (entrance|mouth)s?\b", r"\2, \1 chamber", text)  # one comes in, and into something
        text = re.sub(r"\b(?:that |which )?(?:leads?|leading|opens?|opening) (?:in)?to\b", ", ", text)
        self.number = 1
        if found := re.search(r"\bplan (\d+)\b", text):
            self.number, text = int(found[1]), text.replace(found[0], " ")
        self.set, grounds = tileset, [n.lower() for n in tileset.terrains]
        self.called = {n: tileset.called.get(n, n).lower() for n in grounds}
        self.called |= {n: "water" for n in terrain.wet(tileset)}
        self.gaps = {kind: next((n for name in names for n in grounds if name in (n, self.called[n])), None) for kind, names in roomsense.ALSO.items()}
        solid, deep = [n for word in roomsense.SOLID for n in grounds if word in (n, self.called[n])], next((n for n in self.gaps.values() if n), None)
        open_ = sorted((n for n in grounds if n not in solid and n not in self.gaps.values() and not n[0].isdigit()), key=lambda n: self.called[n] != "grass")
        self.crossing, text = gorges.heard(text, tileset, tiles, next(iter(solid), None), open_, self.gaps, [n for n in map(str.lower, tileset.crossers) if {n, tileset.called.get(n, n).lower()} & {*LED["road"][1]}])  # a gorge cuts all of it in two
        over = re.search(r"\b(islands?|platforms?|islets?)\b|\b(?:over|above|across) (?:an? |the )?(?:[a-z]+ )?(?:chasm|abyss|pit|lake|lava|water|sea)\b", text)  # islands in a chasm instead of holes in the rock
        if not solid and not deep:
            raise ValueError(f"{tileset.title} has no wall, rock, trees or water to put rooms between")
        self.solid = deep if deep and (over or not solid) else solid[0]
        if over and deep:
            self.solid = next((ground for kind, ground in self.gaps.items() if ground and re.search(rf"\b({GAPS[kind]})\b", text)), deep)
        self.floors = [n for n in grounds if n != self.solid and n not in self.gaps.values() and n not in solid and not n[0].isdigit()]
        self.whole, self.pieces = (None, []) if self.floors else set_pieces(tileset, self.solid)  # chambers that are put down whole
        if self.whole:
            self.floors, self.called[self.whole] = [self.whole], "floor"
        self.cells = cells(tileset, self.solid, 25 if self.whole or not self.floors else 4)
        self.outside, self.over = not tileset.interior and self.solid not in ("black", "wall"), self.solid in self.gaps.values()  # over: islands instead of holes in the rock
        self.share = 0.24 if self.crossing else 0.38 if self.outside else 0.2  # of the ground is open, before the passages
        self.wide = 0.56 if "underdark" in tileset.title.lower() and not self.over else 0  # there it is more: the caverns grow until only walls are left between them
        if self.outside and self.gaps.get("water") and BOG.search(text) and not re.search("swamp|marsh|bog", tileset.title, re.I):  # it was a dry meadow with a name
            dry = re.search(rf"\b(?:no|without) (?:water|ponds?|pools?)\b|\b(?:{GAPS['water']})\b", BOG.sub(" ", text))
            text = BOG.sub("" if dry else "two ponds, a lake", text, count=1)
            text = re.sub(r"^[\s,]+|(?<=,)\s*,", "", BOG.sub(" ", text)) or "trees"
        built = re.search(r"\b(built|regular|rectangular)\b", text)
        self.natural = not built and bool(NATURAL.search(f"{tileset.title} {text}")) and not any(n in self.floors for n in ("livingroom", "rich"))
        text = A_FIRE.sub(lambda hit: ("with " if hit["where"] else "") + ("a campfire" if self.natural else "a fireplace"), text)
        self.maze, self.line = bool(re.search(r"\b(maze|labyrinth\w*|winding|twisting|twisted)\b", text)), bool(re.search(r"\b(linear|in a row|one after (?:the )?(?:other|another)|chain)\b", text))
        self.loops = 0 if self.line else 0.6 if re.search(r"\b(loops?|maze|labyrinth\w*|circles?)\b", text) else 0.15 if self.natural else 0.3
        self.bridge, self.tracks = not self.crossing and bool(re.search(r"(?<!\bbroken )(?<!\bcollapsed )(?<!\bruined )\bbridges?\b", text)), bool(re.search(r"\b(tracks?|rails?|carts?)\b", text))
        crossers = {name: what.lower() for what in tileset.crossers for name in (what.lower(), tileset.called.get(what.lower(), what).lower())} if self.outside else {}
        self.lines, self.led = {kind: next((crossers[name] for name in names if name in crossers), None) for kind, (_, names) in LED.items()}, {}  # led: {"road": how the tileset calls it}, those that were asked for
        self.rooms, self.ways_in, self.gap, self.landmarks, self.unknown, self.asks, self.people = [], [], None, [], [], {}, []
        self.lost, self.speaks_of = {}, None  # {what no plan knows: where it was said to be}: the number of the room of which the words speak, or "the passage"
        self.among = 0  # how many levels the land rises between the clearings: 1 for hills, 2 for mountains
        self.lies = ()  # at which sides of the area the water lies: ("south", "west")
        self.coast = False  # whether all of one side is water, with a shore before it
        self.yards, self.place = [], []  # yards: they come after the other rooms, for a village with a smithy is more than that. place: the furniture that was named for all of it, and not for one room
        self.strewn, self.wooded = [], self.outside and any(re.search(r"tree|forest|wood", name) for n in grounds for name in (n, self.called[n]))  # strewn: the rocks and logs that lie around in all of the land
        self.now, self.later, self.bare = -1, [], []  # the room that was heard last; [(furniture, roomsense.Place, the words)] for rooms that only the finished plan can count; True or a Place for what stays empty
        self.ledges = 0 if re.search(r"\b(flat|even|level ground|(?:no|without) (?:%s))" % LEDGE.pattern[3:-3], text) else None  # None: as many as such areas have
        spoken = LEVEL.sub("floor", text, count=1) if " with " in text and LEVEL.search(text.split(" with ")[0]) else text
        parted = lambda words: phrases.parted(words, names_room, lambda part: bool(WAY_IN.search(part)), is_layout, somebody, crowd, about_room)
        said, among, beyond = parted(spoken), False, {}
        if self.crossing:
            pieces = [(side, one) for side, words in self.crossing.parts for one in parted(words)]
            said, beyond = [one for _, one in pieces], {n: side for n, (side, _) in enumerate(pieces)}
        for number, one in enumerate(said):
            among = bool(re.fullmatch(phrases.AMONG, one.joint) and self.spare() or among and one.joint not in (".", ";"))
            if not one.place and not (self.crossing and gorges.place(self, one.text, beyond[number])):
                before = len(self.rooms), len(self.yards), len(self.landmarks)
                if number == 1 and not self.rooms and self.set.interior and self.floors and not self.whole and (hit := BEHIND.search(one.text)) and not hit["what"] and names_room(one.text[:hit.start()]) and WHOLE.search(said[0].text):  # "a tavern, a hidden room behind it": then the taproom is there, too
                    self.hear(next((rooms.partition(", ")[0] for name, rooms in TYPICAL.items() if re.search(rf"\b({name})\b", said[0].text)), "a hall"))
                self.hear(one.text, whole=not number and not self.crossing, among=among)
                if self.crossing:
                    self.landmarks[before[2]:] = [(entry, gorges.Spot(None, bool(beyond[number]))) for entry, _ in self.landmarks[before[2]:]]
                    for room in (*self.rooms[before[0]:], *self.yards[before[1]:]):
                        room["beyond"] = beyond[number]
        parts, many = [one.text for one in said if not one.place] or ["the land"] * bool(self.crossing), len(said)
        self.through = self.outside and not self.crossing and bool(parts and THROUGH.search(parts[0]))
        if self.through:
            self.line, self.loops, self.ways_in = True, 0, self.ways_in or [(side, None, None) for side in [*dict.fromkeys(re.findall(r"\b(north|south|east|west)", parts[0]))][:2]]
        named = {room["said"] for room in self.rooms if room.get("called") or room.get("kind") or "cell" in room}
        self.about = ", ".join(parts), ", ".join(part for n, part in enumerate(parts) if not n and not self.crossing or not any(those in part for those in named))
        for one in said:
            if one.place:
                self.put(one, parts[0])
        house = next((rooms for name, rooms in TYPICAL.items() if re.search(rf"\b({name})\b", text)), None)
        if len(self.rooms) == 1 and many > 1 and self.natural and self.floors and WHOLE.search(parts[0]) and self.rooms[0].get("called") and re.search(r"\bwith\b", spoken):  # "a smugglers' cave with a hidden store": there is
            self.rooms.insert(0, {"size": "large", "ground": self.floor(parts[0]), "called": None, "said": parts[0], "kind": None})  # a cave, too
            self.asks = {n + (n >= 0): those for n, those in self.asks.items()}
        own = self.own(parts[0]) if parts else None
        extra = self.rooms if len(self.rooms) == 1 and many > 1 and self.rooms[0].get("said") != parts[0] and WHOLE.search(parts[0]) and re.search(rf"\b(?:with{'' if own else '|and'}) (?:an?|the|one)\b", spoken) else []
        extra = extra or (self.rooms if self.rooms and WHOLE.search(parts[0]) and all(room.get("meant") for room in self.rooms) else [])  # "a house, two cooks in the kitchen": whoever speaks of the kitchen means that it has one
        if extra and not (house := next((rooms for name, rooms in TYPICAL.items() if re.search(rf"\b({name})\b", parts[0])), None)):
            extra = []
        if (extra or not self.rooms) and house and any(n in self.floors for n in ("livingroom", "rich")):
            most, self.rooms, asks = 0, [], {n: those for n, those in self.asks.items() if n >= 0}  # "a cottage with a hidden cellar" has a living room, too
            self.asks = {n: those for n, those in self.asks.items() if n < 0}
            for part in house.split(", "):
                if not any(set(re.findall(r"[a-z]{3,}[a-rt-z]", part)) - {"room", "large", "small", "three", "five"} & set(re.findall(r"[a-z]{3,}[a-rt-z]", room["said"])) for room in extra):
                    self.hear(part)
                space = sum(4 if "cell" not in r else 2 for r in self.rooms)
                if space > tiles * 0.45 and most:
                    del self.rooms[most:]
                    break
                most = len(self.rooms)
            self.asks |= {len(self.rooms) + n: those for n, those in asks.items()}
            self.rooms += extra
        listed = any(room.get("called") not in (None, "Room") for room in self.rooms) or self.rooms and spoken.partition(parts[0])[2].startswith(" and ")
        if own and listed and not extra and not any(re.search(rf"\b(?:{own})\b", room["said"]) or not room.get("kind") and THE_HALL.match(room["said"]) for room in self.rooms):  # who begins a list of rooms with a shop wants the shop, too, and a tavern with two bedrooms has a taproom
            many = len(self.rooms)
            self.hear(re.sub(r"\binn\b", "tavern", parts[0]))
            if len(self.rooms) > many:
                self.rooms.insert(0, self.rooms.pop())
                self.asks = {n + (n >= 0): those for n, those in self.asks.items()}
        elif own and listed and not extra and (hall := next((room for room in self.rooms if not room.get("kind") and THE_HALL.match(room["said"])), None)) and (ground := self.named(re.sub(r"\binn\b", "tavern", parts[0]))):
            hall["ground"] = ground  # the hall of a tavern has its floor
        if -1 in self.asks:  # said before any room was: it belongs into the first
            self.asks[0] = [*self.asks.pop(-1), *self.asks.get(0, ())]
        if self.bridge and self.lines["road"] and "bridge" not in crossers and (self.gap or "stream" in self.led):  # there a road that crosses water is one
            self.led["road"] = self.lines["road"]
        if self.bridge and ("stream" in self.led or "bridge" in crossers and (self.gap or self.over)):  # "a brook with a bridge": it goes onto the stream when that is there, see villages/hamlet.py. And over a lake span() draws it
            self.landmarks = [one for one in self.landmarks if "bridge" not in one[0]["path"][-1].lower()]
        self.unknown += [hit[0] for said, has in SCENES if self.outside and (hit := said.search(text)) and not (tileset.heights and hit[0].lower() == "mountains") and not re.search(has, tileset.title, re.I) and not any(hit[0] in one for one in self.unknown)]
        settled = self.outside and not self.crossing and self.called[self.solid] != "building" and parts and SETTLED.search(parts[0]) and not self.rooms
        if not self.rooms:
            if not self.floors:
                raise ValueError(f"{tileset.title} has no open ground for rooms, only ready-made ones: {', '.join(e['path'][-1] for e in tileset.entries)}. Lead a Corridor (path) and place them")
            self.rooms = self.ordinary(text, tiles)[:max(1, tiles // 300) if settled else 2 if self.coast else max(2, tiles // 60) if self.crossing else max(2, tiles // 40) if self.through else max(2, tiles // 80) if self.among else None]
        elif all(room.get("meant") for room in self.rooms) and self.floors and not self.whole and WHOLE.search(parts[0]):  # there is more in a castle than the kitchen that the cook is in
            more = self.ordinary(text, tiles)[len(self.rooms):]
            self.asks = {n + (len(more) if n >= 0 else 0): those for n, those in self.asks.items()}
            self.rooms = more + self.rooms
        for asks, place, _ in self.later:
            for n in (self.rooms_like(place) or range(len(self.rooms))) if place.which == "each" else ():
                self.asks[n] = [*self.asks.get(n, ()), *(ask for ask in asks if ask[::2] not in [own[::2] for own in self.asks.get(n, ())])]  # "a treasury with three chests, a chest in each"
                self.rooms[n].setdefault("hint", interiors.hinted(place.what, self.natural))
        self.each = [ask for asks, place, _ in self.later if place.which == "each" for ask in asks]
        self.later = [one for one in self.later if one[1].which != "each"]
        self.hints = [(place, hint) for _, place, _ in self.later if (hint := interiors.hinted(place.what, self.natural)) and hint not in ("den", "lair")]  # an ogre may live in a treasury, but a king has no throne in a guard room
        for n, room in enumerate(self.rooms):  # what gets furniture of its own, is all there is, or has another room behind it, needs open ground: a ready one has one door
            if "cell" in room and room["said"] and self.floors and not self.whole and KINDS.search(room["said"]) and (len(self.rooms) == 1 and tiles > 8 or n in self.asks or any(other.get("after") == room["said"] for other in self.rooms)):
                self.rooms[n] = {"size": None, "ground": self.floor(room["said"]), "called": room["called"], "said": room["said"], "kind": KINDS.search(room["said"])[0]}
        self.rooms += self.yards
        self.unmet = measures.unmet(measures.given(self.rooms if self.floors and not self.whole else [], measured, self.floor))
        if self.crossing:
            gorges.shared(self.rooms, self.crossing.ground)
        if self.outside and (SQUARE.search(text) or settled):  # so many corners a side are one tile less: 4 x 4 tiles at least, 5 x 5 with stalls and a crowd
            next((room for room in self.rooms if SQUARE.search(room["said"])), self.rooms[0])["side"] = next((side for side in (*(range(11, 6, -1) if settled and not SMALL.search(parts[0]) else ()), 6 if CROWD.search(text) or settled else 5, 5, 4, 3) if side * side * (2.4 if side > 6 else 1.6) < tiles), 0)
        if self.ledges and CASTLE_UP.search(text):  # the well of the village got the hill, and the castle fitted nowhere. What is not here comes after the plan, each where there is room
            self.landmarks = [one for one in self.landmarks if "castle" in one[0]["path"][-1].lower()]
        self.crowned = self.ledges == 1 and not AT_ITS_FOOT.search(text) and bool(self.landmarks or A_HOUSE.search(text))  # a house stands on the hill, and some come only after the plan
        most = 7 + bool(self.landmarks or self.crowned)  # corners a side, with the slopes and some ground around it
        if self.crowned and self.landmarks:  # a castle needs a larger one
            most = max(most, 5 + max(tileset.groups[self.landmarks[0][0]["group"]][side] for side in ("rows", "columns")), 8 + (len(self.landmarks) > 1))
        for room in [room for room in self.rooms if "cell" not in room and not {"side", "rect"} & room.keys() and room["size"] != "small"][:self.ledges or 0] if self.outside else ():
            room["side"] = next((side for side in range(most, 3, -1) if side * side * (2.4 if self.ledges == 1 else 3.5 * self.ledges) < tiles), 0)  # a hill needs a clearing around it
        if self.outside and self.bridge and self.gap and len(self.rooms) == 1 and tiles > 30 and "bridge" in (str(name).lower() for name in tileset.crossers):  # a bridge leads somewhere: the other side of the water
            self.rooms.append({"size": "small", "ground": self.floor(text), "said": ""})
        below = (tileset.interior or "underdark" in tileset.title.lower()) and not any(n in self.floors for n in ("livingroom", "rich")) or bool(re.search(r"\b(cellar|basement|vaults?|dungeon)\b", text)) and len(self.rooms) < 3
        if not any(kind is None or kind == "up" and below or kind == "down" and re.search(r"\b(upper|top|second|attic|upstairs)\b", text) for _, kind, _ in self.ways_in):  # the stairs that were asked for lead further, not in
            self.ways_in.insert(0, (next(iter(re.findall(r"\b(?:from|in|at) the (north|south|east|west)", " ".join(p for p in parts if not WAY_IN.search(p)))), None), None, None))
        if "road" in self.led and tiles >= 20 and not any(kind for _, kind, _ in self.ways_in):  # it comes from somewhere and leads on
            self.ways_in += [(way, None, None) for way in ("across", "beside", "across from that")[:3 if re.search(r"\bcross ?roads?\b", text) else 1]][max(0, len(self.ways_in) - 1):]
        if (self.through or self.crossing) and len(self.ways_in) < 2:
            self.ways_in.append(("across", None, None))
        self.ways_in.sort(key=lambda way: way[1] is not None)
        for number, room in enumerate(r for r in self.rooms if r.get("ground") == self.whole and self.whole):
            named = [e for e in self.pieces if any(word in room["said"].split() for word in plain(e["path"][-1]).split() if word != "room")]
            room["feature"] = (named or self.pieces)[number % len(named or self.pieces)]
        self.people, self.unknown, self.later = [back(one) for one in self.people], [back(one) for one in self.unknown], [(asks, place, back(said)) for asks, place, said in self.later]
        for room in self.rooms:
            room |= {key: back(room[key]) for key in ("said", "after") if key in room}

    def ordinary(self, text, tiles):
        """As many rooms as such an area mostly has, if nobody names any"""
        rate = (6.5 if self.natural else 5) * (0.6 if SMALL.search(text) else 1)
        return [{"size": None, "ground": self.floor(text), "said": ""} for _ in range(max(1 if tiles < 12 else 2, min(MOST, round(tiles * rate / 100))))]

    def own(self, part):
        """What else a room is called that has the name of its building, such as a shop or a tavern, or None. In "a guild under the tavern" and "a shop owner's house" the name stands for something else"""
        name = JOINT.split(re.sub(r"^(?:the )?(?:inside|interior) of ", "", part))[0].strip()
        return next((also for names, also in OWN if self.set.interior and re.search(rf"\b(?:{names})(?: interior| building| house)?$", name)), None)

    def side(self):
        """How many tiles a side these rooms need, about, or 0 if nobody can say"""
        many = [2 if "cell" in room else math.prod(room["rect"]) if "rect" in room else max(usual(room) or (0,)) for room in self.rooms]
        return max(math.ceil((sum(many) / (0.6 if len(many) == 1 else 0.3)) ** 0.5) + 1, *(max(room["rect"]) + 2 for room in self.rooms if "rect" in room), 0) if all(many) else 0

    def want(self, asks, room=None):
        """Furniture for one of the rooms, or for the one that was heard last. "A tavern with ten stools", "five chambers, three chests" are said of all the place"""
        n = self.now if room is None else room
        those = [k for k, one in enumerate(self.rooms) if n >= 0 and room is None and one["said"] == self.rooms[n]["said"]]
        if len(those) > 1 and any(self.rooms[n].get(key) for key in ("cell", "called", "kind")):  # "three guest rooms, six beds": two in each
            shared = [ask for ask in asks if isinstance(ask[1], furniture.Only) and ask[1] >= len(those)]
            for role, many, where in shared:
                for k, share in roomsense.shares(many, those, True).items():
                    self.asks.setdefault(k, []).append((role, share, where))
            asks = [ask for ask in asks if ask not in shared]
        elif n < 0 or len(those) > 1:
            self.place += asks
        self.asks.setdefault(n, []).extend(asks)

    def there(self, room, more=()):
        """All that shall stand in one of the rooms. more: what was said of that one by its place, "a chest in each, three in the last" are three there"""
        return *(ask for ask in self.asks.get(room, ()) if ask not in self.each or ask[::2] not in [one[::2] for one in more]), *more

    def spare(self):
        """The rooms that nobody has said anything about yet but that they are there"""
        return [n for n, room in enumerate(self.rooms) if not ("cell" in room or room["size"] or n in self.asks or any(room.get(key) for key in ("called", "kind", "at", "bare")))]

    def add(self, new, among=False, at=None, after=""):
        """New rooms of the wish. among: they are some of those that were counted before, "five chambers: a crypt, two cells". at: which one it shall be, a roomsense.Place. after: what was said of the one it lies
        behind"""
        for room in new:
            free = self.spare() if among and ("cell" in room or room.get("called") or room.get("kind") or room["size"]) else []
            self.now = free[0] if free else len(self.rooms)
            self.rooms[self.now:self.now + 1] = [room | ({"at": at} if at else {}) | ({"after": after} if after else {})]
            self.speaks_of = room["said"]

    def rooms_like(self, place):
        """The rooms of the wish that are called like the one in these words, "the kitchen", "each cell": [their numbers]. Any room is a room"""
        one = roomsense.SAID.match(place.room)
        words = roomsense.single(f"{one['before']}{one['noun']}".lower()) if one else "room"
        said, kind = [f"{room.get('called') or ''} {room['said']}".lower() for room in self.rooms], interiors.recipe_of(words)
        if words == "room" or place.which == "each" and not kind and re.fullmatch(roomsense.ANY, words):
            return [*range(len(said))]
        asked, names = roomsense.marks(place.room), [roomsense.marks(roomsense.name_in(room["said"])) for room in self.rooms]
        if asked and (called := [n for n, its in enumerate(names) if asked == its] or [n for n, its in enumerate(names) if asked < its]):  # "the chief's hall" is the hall of the chief
            return called
        return [n for n, text in enumerate(said) if re.search(rf"\b{re.escape(words)}", text)] or [n for n, text in enumerate(said) if kind and interiors.recipe_of(text) is kind]

    def put(self, said, whole):
        """A part of the words that is about one of the rooms: what stands there, who is there, a way that leads on from it, or what that room is. whole: the words for all of it"""
        place, each = said.place, said.place.which == "each"
        words = place.what
        if self.outside and phrases.OPEN.fullmatch(place.noun) and not said.turns and not CAMP.search(words):  # an area that is there has no rooms outdoors, so whoever makes a bear hears where it is wanted
            return self.unknown.append(said.text)
        if said.turns:
            if EMPTY.fullmatch(said.text):
                self.bare.append(True if each else place)
            elif only_size(said.text) and not each:
                for n in (self.rooms_like(place) if not place.which else self.spare())[:1]:
                    self.rooms[n] |= {"size": "small" if SMALL.search(said.text) else "large"} | ({"at": place} if place.which else {})
            elif names_room(said.text) or CAMP.search(said.text):
                for _ in self.spare() or [0] if each else [0]:
                    self.hear(said.text, among=True, at=None if each else place)
            else:
                self.unknown.append(f"{place.room} is {said.text}")
            return
        if not place.which and not self.rooms_like(place) and place.noun not in whole and (KINDS.search(place.room) or ROOM.search(place.room)):  # "a cook in the kitchen": there is one, then
            many = len(self.rooms)
            self.hear(re.sub(r"^(?:the|its|their) ", "", place.room))
            for room in self.rooms[many:]:
                room["meant"] = True
        found, asks = self.feature(words), self.counted(place.rest, each) if self.set.interior else []
        made = self.set.interior and self.made_of(place.rest)
        if WAY_IN.search(words) and not asks:
            return self.way_in(words, place)
        there = somebody(words)
        if CAMP.search(words) and place.which not in ("", "each", "number") and not asks:  # "a bandit camp in the second chamber": that is what the second one is, and somebody is there
            self.people += [said.text] * there
            return self.hear(words, among=True, at=place)
        if found and found[0] not in self.pieces:
            self.landmarks += [(found[n % len(found)], place) for n in range(min(many(words, plain(found[0]["path"][-1])), 6))]
            return
        those = self.rooms_like(place) if not place.which else []
        if (asks or there) and (place.which or not those and place.noun not in whole):
            self.later.append((asks, place, said.text))
        elif asks:
            self.want(asks, *those[:1])
        if there:
            self.people.append(said.text)
        elif not asks and not made:
            self.hear(words) if is_layout(words) else self.unknown.append(said.text)

    def made_of(self, part):
        """ "An iron chest": the game has none, so it is left over, and make_thing makes it -> whether there was any"""
        those = [what for _, what in madeof.left_over(part)]
        self.unknown += those
        return bool(those)

    @staticmethod
    def counted(part, each=False):
        """The furniture that these words name: [(role, how many, where)]. A king on his throne needs one. each: it is said of each room, "a chest in each" """
        if (who := PEOPLE.search(OWNED.sub(lambda hit: " " * len(hit[0]), part))) and not [at for at, *_ in furniture.spans(part) if at < who.start()]:
            part = ", ".join(re.sub(r"^(?:the|his|her|their|its) ", "a ", one) for one in STANDS_AT.split(part)[1:])
        made = dict(madeof.left_over(part))
        return [(ask.role, wanted(ask, holds=each and ask.role not in LIGHTS), ask.where) for ask in furniture.asked(part) if ask.role not in made]

    def hear(self, part, whole=False, among=False, at=None):
        """One part of the words. whole: the first one, which may be what all of it is. among: a room is one of those that were counted before. at: which one it shall be"""
        some = phrases.SOME_ARE.fullmatch(part) if not whole and self.spare() else None
        if some and (some["of"] or some["is"] or some["a"]) and (names_room(some["what"]) or CAMP.search(some["what"]) or EMPTY.search(some["what"])):  # "one of them is a prison", "the others are empty"
            free = self.spare() if re.search(r"others|rest", some["many"]) else self.spare()[:number_in(some["many"])]
            if EMPTY.search(some["what"]) and not (names_room(some["what"]) or CAMP.search(some["what"])):
                for n in free:
                    self.rooms[n]["bare"] = True
                return None
            return [self.hear(some["what"], among=True) for _ in free if self.spare()] and None
        if phrases.ROW.search(part) and not names_room(part):
            return self.unknown.append(part)
        if self.set.interior and re.search(rf"\b{roomsense.PASSAGE}$", re.sub(roomsense.ON_A_SIDE, "", part).strip()) and not self.named(part) and not KINDS.search(part):
            self.speaks_of = "the passage"
        after = ""
        if not whole and self.rooms and (hit := BEHIND.search(part)) and names_room(part[:hit.start()]):  # "a guard room and a hall behind it"
            front = self.rooms_like(roomsense.Place("", "", "", hit["what"], "", "")) if hit["what"] else [self.now] if self.now >= 0 else []
            part, after = part[:hit.start()].strip(), self.rooms[front[0]]["said"] if front else ""
        if not at and names_room(part) and not whole and (KINDS.search(part) or self.named(part)) and (where := phrases.at_the(part)):  # "a throne room at the end"
            part, at = where
        elif not at and not whole and (where := phrases.turned(part)) and (KINDS.search(where[0]) or self.named(where[0])):  # "a prison in the last chamber" is one of them, as long as nobody said what that one is
            (part, at), among = where, among or bool(self.spare())
        if self.rooms and only_size(part):  # "six chambers, one large"
            size, open_ones = "small" if SMALL.search(part) else "large", [room for room in self.rooms if "cell" not in room and room["size"] is None]
            for room in open_ones[:len(open_ones) if re.search(r"\b(others?|rest|all)\b", part) else number_in(part)]:
                room["size"] = size
            return None
        if (height := LEDGE.search(part)) and not ROOM.search(LEDGE.sub("", part)) and (not WAY_IN.search(part) or re.match("ledge|plateau|terrace", height[0])):
            if self.outside and (land := MOUNTAINS.fullmatch(part.strip())):
                self.among = {"mountains": 2, "hills": 1}[land["what"].lower()]
                return
            self.ledges = (self.ledges or 0) + min(number_in(part, 1 + height[0].endswith("s")), 6) if self.ledges != 0 else 0
            return None
        if WAY_IN.search(part) and not self.named(part) and not ENTRANCE.search(part) or self.ways_in and re.fullmatch(r"(?:one|another|a second|a third)?(?: one| more)? ?(?:from|in|at|to)? ?(?:the )?(?:north|south|east|west)(?:ern side|ern edge)?", part):
            return self.way_in(part)
        if EMPTY.search(part) and (whole and WHOLE.search(part) or not re.sub(r"\b(rooms?|all|them|it|is|are|still|completely|the|of|any)\b", " ", EMPTY.sub(" ", part)).strip()):
            self.bare.append(True)
            if not whole:
                return None
        if not ROOM.search(part) and not KINDS.search(part) and self.set.interior and not self.feature(part) and not (at and CAMP.search(part)):
            if asks := self.counted(part):
                self.want(asks)
            if somebody(part):  # "a king on a throne" is both
                self.people.append(part)
            if self.made_of(part) or asks or somebody(part):
                return None
        if self.outside and self.lies_around(part):
            return None
        if self.outside and self.floors and YARD.search(part) and not self.feature(part):
            self.yards += [{"size": None, "ground": self.floor(part), "called": "Smithy", "said": part, "kind": None, "side": 3} for _ in range(min(many(part, YARD.search(part)[0]), 3))]
            return None
        if self.outside and self.lines["stream"] and self.bridge and not re.match(r"(?:no|without)\b", part) and OVER_A_STREAM.search(part):  # some tilesets have a building of that name: it goes onto the stream when that is there
            self.led["stream"] = self.lines["stream"]
            part = " ".join(OVER_A_STREAM.sub(" ", part).split())
            if not FILL.sub(" ", part).strip():
                return None
        still = part  # of "a road to the gate" that is the gate
        for kind, (said, _) in LED.items() if self.outside and not re.match(r"(?:no|without)\b", part) and not self.feature(part) else ():
            if self.lines[kind] and said.search(part):
                self.led[kind] = self.lines[kind]
                if kind == "road" and not self.ways_in and (sides := re.findall(r"\b(north|south|east|west)", part)):
                    self.ways_in += [(side, None, None) for side in dict.fromkeys(sides)]
                still = " ".join(FILL.sub(" ", said.sub(" ", still)).split())
                if not still:
                    return None
        gap = next((kind for kind, those in GAPS.items() if re.search(rf"\b({those})\b", LED["stream"][0].sub(" ", part) if "stream" in self.led else part)), None)
        if gap and self.solid in self.gaps.values():
            part, gap = re.sub(rf"\b(?:in|over|above|across|on|with)?\s*(?:an?|the)?\s*(?:[a-z]+ )?(?:(?:lakes?|rivers?|streams?|pools?|seas?|flows?) of )?({GAPS[gap]})\b", " ", part), None  # it is all around already
        inside = lambda words: self.set.interior and KINDS.search(words) or (at or not whole and (self.set.interior or self.spare())) and CAMP.search(words) or None
        if gap and not ROOM.search(rest := re.sub(GAPS[gap], "", part)) and not inside(rest):  # "a harbor tavern" is a tavern
            if somebody(part):  # "a fisherman on the pier" is somebody, and there is water for them
                self.unknown.append(part)
            return self.lake(gap, part) if not self.gap or part not in self.unknown else None
        if gap and (self.gaps.get(gap) or gap == "lava" and any(self.gaps.values())) and (hit := re.search(rf"{BY}(?:{GAPS[gap]})\b", part)):  # "a clearing by a lake" is both
            self.lake(gap, hit[0])
            part = " ".join(f"{part[:hit.start()]} {part[hit.end():]}".split())
        kind = inside(part)
        if kind and CAMP.fullmatch(kind[0]) and not self.set.interior:  # it lies in one of the clearings, and some tilesets have a tent for it
            among = True
            self.landmarks += [(found[0], at or self.where(part))] if (found := self.feature(part)) else []
        rest, great = part.replace(kind[0], " ") if kind else part, bool(kind and USUAL[0][0].search(kind[0]))
        size = "small" if SMALL.search(rest) else "large" if LARGE.search(rest) else None
        ground, cell = self.named(part), self.ready(part) if size != "large" and not great or self.whole else None
        if not ground and not cell and not kind and (found := self.feature(part)) and found[0] not in self.pieces:
            self.landmarks += [(found[n % len(found)], self.where(part)) for n in range(min(many(part, plain(found[0]["path"][-1])), 6))]
        elif whole and (it := WHOLE.search(part)) and many(part, it[0]) == 1 and not ROOM.search(WHOLE.sub("", part)):
            return  # "a cave with three chambers": the cave is all of it
        elif ground or cell or kind or ROOM.search(part):
            if not self.floors and not cell:
                raise ValueError(f"{self.set.title} has no open ground for {part!r}, only ready-made rooms: {', '.join(e['path'][-1] for e in self.set.entries)}")
            asked = kind or re.search(CELL_NAMES if cell else FLOOR_NAMES, part)
            called = re.sub(r"(?<!rrack)(?<=[a-z]{3})s$", "", re.sub(r"ies$", "y", asked[0])).strip().capitalize() if asked else None
            called = f"Hidden {called.lower()}" if called and HIDDEN.search(part) else called
            self.add([{"cell": cell[n % len(cell)], "called": called, "said": part} if cell else {"size": size, "ground": ground or self.floor(part), "called": called if ground or kind else None, "said": part, "kind": kind and kind[0]}
                      for n in range(min(many(part, (asked or ROOM.search(part) or [""])[0]), 40))], among, at, after)
        elif whole and CAMP.search(part):  # "a goblin camp" is all of it: they live in the largest clearing
            self.people += [part] * somebody(part)
        elif not WHOLE.search(part) and re.search(r"[a-z]{4,}", part) and not LAYOUT.search(part) and not (whole and self.outside and (WILD.search(part) or any(said.search(part) for said, _ in SCENES))):  # what of it this tileset
            self.unknown.append(still)  # hasn't is told by itself
            self.lost[still] = self.speaks_of if A_THING.match(still) else None

    def lies_around(self, part):
        """Outdoors: "pines" are there as soon as the tileset has a wood, rocks and logs lie at the rim of the open ground, and an altar or three barrels stand in the clearing that they were said for
        -> whether these words say no more than that"""
        if any(said.search(part) for said in (ROOM, KINDS, CAMP, YARD, WAY_IN, *(those for those, _ in LED.values()))) or somebody(part) or self.feature(part) or any(re.search(rf"\b(?:{those})\b", part) for those in GAPS.values()):
            return False
        if self.wooded and TREES.fullmatch(part):
            return True
        asks = [ask for ask in self.counted(part) if ask[0] not in (*interiors.HANGING, *interiors.ON_TOP)]
        one = self.now >= 0 and sum(room["said"] == self.rooms[self.now]["said"] for room in self.rooms) == 1  # "a clearing with rocks", and no "three clearings with rocks"
        self.strewn += [ask for ask in asks if ask[0] in interiors.LYING and not ask[2] and not one]
        if there := [ask for ask in asks if ask not in self.strewn]:
            self.want(there)
        return self.made_of(part) or bool(asks)

    def strewn_over(self, rooms, bare, ends):
        """Which clearing gets how much of what lies around in all of the land -> {its number: asks}. rooms: {number: its tiles}, bare: those that shall be empty, ends: those in which one only comes in"""
        out, those = {}, [n for n in rooms if n not in bare and n not in ends] or [n for n in rooms if n in ends] or [*rooms]
        for role, many, where in self.strewn:
            some = roomsense.shares(many, those, True) if isinstance(many, furniture.Only) else {n: max(2, min(6, len(rooms[n]) // 4)) for n in those} if many > 1 else {max(those, key=lambda n: len(rooms[n])): many}
            for n, share in some.items():
                out.setdefault(n, []).append((role, share, where))
        return out

    def named(self, part):
        """The ground that belongs to the name of a room, such as the living room of a house, or None"""
        return next((n for n in self.floors if self.called[n] not in ("floor", "grass") and re.search(rf"\b({FLOORS.get(self.called[n], re.escape(self.called[n]) + 's?')})\b", part)), None)

    def ready(self, part):
        """The ready-made rooms of that kind, those that were meant most first: a pantry is a small one, a kitchen has a stove"""
        found = next((entries for name, entries in self.cells.items() if re.search(rf"\b({CELLS.get(name, re.escape(name) + 's?')})\b", part)), None)
        if not found:
            return None
        size = lambda e: self.set.groups[e["group"]]["columns"] * self.set.groups[e["group"]]["rows"]
        if SMALL.search(part) and any(size(e) == 1 for e in found):
            return [e for e in found if size(e) == 1]
        if re.search(r"\bkitchens?\b", part) and len(found) > 2:  # the last of the city's is the one with a stove, the others are pantries
            return found[-1:]
        if re.search(r"\b(pantr|larder|stor|closet)", part) and re.match("kitchen", found[0]["path"][-1], re.I):
            return found[:2]
        return found

    def floor(self, part):
        usual = [n for n in self.floors if self.called[n] in ("floor", "grass", "livingroom", "stone", "barrow")]
        suits = [n for kind, those in SUITS if (called := KINDS.search(part)) and kind.search(called[0]) for name in those for n in self.floors if self.called[n] == name]
        return self.named(part) or (self.floors if self.gap else suits or usual or self.floors)[0]

    def lake(self, kind, part):
        if re.match(r"(no|without)\b", part):
            return
        ground = self.gaps.get(kind) or next((g for g in self.gaps.values() if g), None)
        if not ground and re.search(rf"\b(?:{HARBOR})\b", part):
            return self.unknown.append(part)  # "a crate from the docks" in a cellar
        if not ground:
            return self.unknown.append(part)  # the rest of the place can be built, and the answer says that this is missing
        if PIER.search(part) and part not in self.unknown:
            if found := self.feature(part):
                self.landmarks.append((found[0], self.where(part)))
            else:  # the water comes, and whoever hears what is missing can make it
                self.unknown.append(re.sub(rf"^{BY}(?={PIER.pattern})", "the ", part))
        if at := re.search(rf"\b(?:{GAPS[kind]})\b(?:\s+[a-z]+)?\s+(?:along|in|to|on|at)\s+(?:the\s+)?(?:(?:far|whole)\s+)?({A_SIDE})|\b(?:along|in|to|on|at)\s+the\s+(?:(?:far|whole)\s+)?({A_SIDE})\w*\s+(?:[a-z]+\s+){{0,4}}?(?:{GAPS[kind]})\b", part):
            self.lies = tuple(re.findall(r"north|south|east|west", at[1] or at[2]))
        self.coast = self.coast or kind == "water" and self.outside and not self.crossing and bool(COAST.search(part))
        share = 0.2 if re.search(r"\bharbou?r", part) else 0.05 if re.search(r"\b(pools?|ponds?|small|holes?|little)\b", part) else 0.2 if re.search(r"\b(large|big|huge|vast|flooded|great|deep)\b", part) else 0.11
        self.gap = ground, max(share, self.gap[1] if self.gap else 0), None if self.gaps.get(kind) and not (self.outside and LED["stream"][0].search(part)) else re.sub(rf"^{BY}(?={GAPS['lava']})", "", part)
        there = {corners for corners, _ in self.set.shapes}
        beside = [n for n in self.floors if all(tuple((one, 0) for one in corners) in there for corners in ((n, n, ground, ground), (n, self.solid, ground, ground)))]
        beside = [n for n in beside if all(tuple((one, 0) for one in corners) in there for corners in ((n, n, self.solid, self.solid), (n, self.solid, self.solid, self.solid), (n, n, n, self.solid)))] or beside  # sand may lie at the water, and the wood not at the sand
        self.floors = [*beside, *(n for n in self.floors if n not in beside)] if beside else self.floors  # in ruins only the open squares may lie at a chasm

    def way_in(self, part, place=None):
        """Another way in or out. place: the room that it leads out of, a roomsense.Place"""
        sides = re.findall(r"\b(north|south|east|west)", part) or [None]
        kind = "down" if re.search(r"\bdown\b", part) else "up" if re.search(r"\b(stairs?|stairways?|up|ladders?)\b", part) else None
        many = max(len(sides), number_in(re.sub(r"\bin\b", "", part)))
        self.ways_in += [(sides[n] if n < len(sides) else None, kind, place) for n in range(min(many, 6))]

    def feature(self, part):
        """The features of the tileset that the words name, such as "a mineshaft", or House 1 and House 2 for "six houses": not six times the same one"""
        words = plain(part)
        hits = [e for e in self.set.entries if len(name := plain(e["path"][-1])) > 3 and re.search(rf"\b{re.escape(name)}(e?s)?\b", words) and not EXIT.search(name)]
        best = max((plain(e["path"][-1]) for e in hits), key=len, default="")
        return [e for e in hits if plain(e["path"][-1]) == best]

    @staticmethod
    def where(part):
        return "last" if re.search(r"\b(last|end|deepest|farthest)\b", part) else "first" if re.search(r"\b(first|entrance)\b", part) else "largest"


# ---- one plan --------------------------------------------------------------------------------
def blob(size, natural, deal, start=1, plain=False):
    """Corners of one room around (0, 0): grown for a cave, a rectangle or an L for what somebody built. start: the least width. plain: no L"""
    if not natural:
        wide = max(1, min(size, round((size * deal.uniform(0.6, 1.7)) ** 0.5)))
        deep = max(1, round(size / wide))
        spots = {(x, y) for x in range(wide) for y in range(deep)}
        if wide > 2 and deep > 2 and not plain and deal.random() < 0.25:  # an L
            left, low = deal.random() < 0.5, deal.random() < 0.5
            spots -= {(x, y) for x, y in spots if (x < wide // 2) == left and (y < deep // 2) == low}
        return spots
    spots, rim, new = set(), {}, [(x, y) for x in range(start) for y in range(start)]  # rim: how many of the spots lie beside each place around them
    x1 = y1 = 0
    x2 = y2 = start - 1
    while True:
        for x, y in new:
            spots.add((x, y))
            rim.pop((x, y), None)
            for dx, dy in SIDES:
                if (at := (x + dx, y + dy)) not in spots:
                    rim[at] = rim.get(at, 0) + 1
            x1, y1, x2, y2 = min(x1, x), min(y1, y), max(x2, x), max(y2, y)
        if len(spots) >= size:
            return spots
        rims, weights = sorted(rim), []
        for x, y in rims:
            wide, deep = max(x2, x) - min(x1, x) + 1, max(y2, y) - min(y1, y) + 1
            weights.append(rim[x, y] ** 1.6 / max(1, max(wide, deep) / min(wide, deep) - 1.2) ** 2)
        new = deal.choices(rims, weights)


def usual(room):
    """How many corners a room can have that is called by what it is for, or None"""
    return next((those[("small", None, "large").index(room["size"])] for kind, those in USUAL if kind.search(room["kind"])), None) if room.get("kind") else None


def sizes(rooms, natural, space, deal, least=1, share=0.2):
    """How many corners each room gets, together about as many as there is space for. share: how much of it is open ground in the game's own areas of that kind"""
    out = [math.prod(room["rect"]) if "rect" in room else max(least, deal.choice(usual(room)) if usual(room) else deal.choice((1, 1, 2)) if room["size"] == "small" else deal.choice((6, 8, 9, 12)) if room["size"] == "large"
               else deal.choice((1, 2, 2, 3, 4, 4, 6, 8) if natural else (1, 2, 2, 4, 4, 6))) for room in rooms]
    ordinary = [n for n, room in enumerate(rooms) if room["size"] is None and not usual(room) and "rect" not in room]
    if len(out) > 2 and ordinary and len(ordinary) == len(out):  # one room to remember
        out[deal.choice(ordinary)] = deal.choice((6, 7, 8, 9))
    grow = min(3 if share > 0.3 else 1.7, space * share / sum(out))
    if grow > 1:  # few rooms in a large area are larger ones
        out = [n if room["size"] == "small" or usual(room) or "rect" in room else round(n * grow) for n, room in zip(out, rooms)]
    most, floor = max(1, int(space * (max(0.3, share) if len(out) > 1 else 0.6))), [math.prod(room["rect"]) if "rect" in room else max(least, room.get("side", 0) ** 2) for room in rooms]
    out = [max(those) for those in zip(out, floor)]
    while sum(out) > most and any(n > low for n, low in zip(out, floor)):
        out[max(range(len(out)), key=lambda n: (out[n] > floor[n], out[n], -n))] -= 1
    return out


def far(a, b):
    """The least distance between two sets of corners, along the longer side"""
    return min(max(abs(x - u), abs(y - v)) for x, y in a for u, v in b)


class Room:
    """One of a plan: open ground of its own, or a ready-made one of the tileset with its openings. wished: which one of the wish's rooms it is, for the ready-made ones come last here"""
    def __init__(self, name, spots, tiles, ground=None, ports=None, extra=None, said="", kind=None, wished=None):
        self.name, self.spots, self.tiles, self.ground, self.ports, self.extra, self.said, self.kind, self.wished = name, spots, tiles, ground, ports or {}, extra, said, kind, wished


class Kind(NamedTuple):
    """What kind of room one of a plan is"""
    said: str  # the words for it
    ready: bool = False  # a ready-made one of the tileset, with furniture of its own
    asks: tuple = ()  # what was named that shall stand in it: (role, how many, where), see furniture.asked
    about: str = ""  # the word of the user that tells what it is for. In the castle a prison lies on ground that is called "Guard room"
    bare: bool = False  # it gets no furniture but what was named for it
    whole: tuple = ()  # the words for all of the place, without what somebody said about one room: an altar in the last chamber makes no temple of the others. And the same without the rooms that have a name
    place: tuple = ()  # those asks that were said of all the place, see interiors.shared_out
    called: str = ""  # what the user said for it, in which its name is, see roomsense.name_in


class Planned(NamedTuple):
    """What a plan has drawn into a Land"""
    said: list  # in words, with places to put things
    extras: list  # the features to put there, as for place
    rooms: dict  # {number of a room: its tiles}
    doors: dict  # {tile: the blueprint of the door that hangs in its doorways}
    way_in: set  # the tiles with the door that leads out
    passages: dict  # {tile: the looks it may have}, where another look has fallen in and nobody gets through
    kinds: dict  # {number of a room: Kind}


class Draft:
    """One way to do it"""
    def __init__(self, land, wish, box, deal, seed, names):
        self.land, self.wish, self.box, self.deal, self.seed, self.names = land, wish, box, deal, seed, names
        self.rooms, self.entered, self.extras, self.reserved, self.lake, self.left, self.bridged, self.built_on = [], [], [], set(), set(), [], False, set()
        self.sea, self.shore = self.coastline() if wish.coast else (set(), set())
        self.links, self.trunk, self.doorsteps = [], [], []  # doorsteps: the tiles of each way in
        self.cut = gorges.cut(box, wish.crossing, deal, next((side for side, kind, _ in wish.ways_in if side in SIDE and not kind), None)) if wish.crossing else None
        self.crown = set()  # the tiles of the house that stands on the hill
        self.risen = False  # whether the land between the clearings went up
        self.ledges = []  # [(the corners of ground that lies higher, the tile with the slope that leads up, the side its foot is on)]
        self.laid, self.lanes = set(), []  # roads and streams: their edges, and [(which of both, its tiles)]

    def coastline(self):
        """(the corners of the sea along one side, those of the shore before it)"""
        x1, y1, x2, y2 = self.box
        ends = {side for side, kind, _ in self.wish.ways_in if side in SIDE and not kind}
        dx, dy = SIDE[self.wish.lies[0] if self.wish.lies else self.deal.choice([side for side in sorted(SIDE) if side not in ends] or sorted(SIDE))]
        deep, long = (x2 - x1, y2 - y1) if dx else (y2 - y1, x2 - x1)
        most, out, sea, shore = max(2, round(deep * 0.3)), self.deal.randint(2, max(2, round(deep * 0.3))), set(), set()
        for n in range(long + 1):
            out = min(most, max(1, out + self.deal.choice((-1, 0, 0, 0, 1))))  # never steeper than one corner a tile: there is no piece of coast for it
            at = lambda m, n=n: ((x2 - m if dx > 0 else x1 + m), y1 + n) if dx else (x1 + n, (y2 - m if dy > 0 else y1 + m))
            sea |= {at(m) for m in range(out + 1)}
            shore |= {at(m) for m in range(out + 1, most + 1 + max(2, round(deep * 0.17)))}
        return sea, shore

    def inside(self, x, y):
        return self.box[0] <= x < self.box[2] and self.box[1] <= y < self.box[3]

    def open_rooms(self):
        return [n for n, room in enumerate(self.rooms) if not room.extra]

    def heads(self):
        """The open tiles right before and behind the bridge over a gorge"""
        return {min(head) for head in self.cut.heads} if self.cut else set()

    def together(self, a, b):
        """Whether no gorge lies between these two rooms"""
        return not self.cut or self.cut.side[min(self.rooms[a].spots)] is self.cut.side[min(self.rooms[b].spots)]

    # ---- rooms ---------------------------------------------------------------------------
    def pack(self):
        """Puts the open rooms down, the large ones first, each near another one but not touching it"""
        x1, y1, x2, y2 = self.box
        those = [n for n, room in enumerate(self.wish.rooms) if "cell" not in room]
        wanted = [self.wish.rooms[n] for n in those]
        least = 4 if self.wish.over else 1  # a bridge needs a straight shore
        many, found, taken = sizes(wanted, self.wish.natural, (x2 - x1 - 1) * (y2 - y1 - 1) - len(self.sea | self.shore), self.deal, least, self.wish.share) if wanted else [], {}, self.sea | self.shore
        if green := self.sea and next((n for n, room in enumerate(wanted) if room.get("side", 0) > 4), None) is not None:  # a village lies right at the shore, for both beside each other need more than there is
            taken = set(self.sea)
        many = [4] * len(many) if self.wish.whole else many
        for n in sorted(range(len(many)), key=lambda n: -many[n]):
            best, side = None, wanted[n].get("side")
            if green and side:
                side = min(side, max(4, (x2 - x1 if (x1, y1 + 1) in self.sea or (x2, y1 + 1) in self.sea else y2 - y1) - max(2, round((x2 - x1) * 0.3)) - 2))
            for _ in range(150 if self.cut else 50):
                spots = self.measured(wanted[n]["rect"]) if "rect" in wanted[n] else self.along(wanted[n]) if wanted[n].get("long") else blob(many[n], True, self.deal, side) if side else blob(many[n], self.wish.natural, self.deal, 2 if self.wish.over or self.wish.whole else 1, bool(wanted[n].get("kind")))
                low_x, low_y, high_x, high_y = min(x for x, _ in spots), min(y for _, y in spots), max(x for x, _ in spots), max(y for _, y in spots)
                if x2 - x1 - 2 < high_x - low_x or y2 - y1 - 2 < high_y - low_y:
                    continue
                dx, dy = self.deal.randint(x1 + 1 - low_x, x2 - 1 - high_x), self.deal.randint(y1 + 1 - low_y, y2 - 1 - high_y)
                spots = {(x + dx, y + dy) for x, y in spots}
                if any((x + a, y + b) in taken for x, y in spots for a in (-1, 0, 1) for b in (-1, 0, 1)):
                    continue
                if self.cut and (spots & self.cut.band or any(self.cut.side[spot] is not wanted[n]["beyond"] for spot in spots)):
                    continue
                if green and side and not spots & self.shore:
                    continue
                near = min((far(spots, other) for other in found.values()), default=2)
                middle = abs(sum(x for x, _ in spots) / len(spots) - (x1 + x2) / 2) + abs(sum(y for _, y in spots) / len(spots) - (y1 + y2) / 2)
                worth = -abs(near - 2.6) + (-0.12 if side else 0.12) * middle + self.deal.random()  # caves reach to the edges, a village lies in the middle
                if best is None or worth > best[0]:
                    best = worth, spots
            if best is None:
                return False
            found[n] = best[1]
            taken |= best[1]
        if self.wish.wide:
            self.widen({n: spots for n, spots in found.items() if wanted[n]["size"] != "small" and "rect" not in wanted[n]}, taken)
        land = self.land
        for spot in ((x, y) for x in range(x1, x2 + 1) for y in range(y1, y2 + 1)):  # rock everywhere, then the rooms
            land.corner[spot] = self.wish.solid, land.corner[spot][1]
        for n, spots in sorted(found.items()):
            land.paint(spots, wanted[n]["ground"])
            tiles = {(x - dx, y - dy) for x, y in spots for dx, dy in AROUND}
            self.rooms.append(Room(wanted[n].get("called") or roomsense.name_in(wanted[n]["said"]).capitalize() or self.wish.called[wanted[n]["ground"]].capitalize(), spots, tiles, wanted[n]["ground"], said=f"{wanted[n].get('called') or ''} {wanted[n]['said']}".strip(), kind=wanted[n].get("kind"), wished=those[n]))
            if piece := wanted[n].get("feature"):  # no brush paints its ground, so it comes before the passages
                self.stand(piece, min(x for x, _ in tiles), min(y for _, y in tiles), 0)["first"] = True
                self.rooms[-1].name = piece["path"][-1]
        if self.sea:
            ground = self.wish.floors[0]
            land.paint(self.sea, self.wish.gap[0])
            land.paint(self.shore, ground)
            if sand := next((n for n in self.wish.floors if n != ground and re.search(r"\b(?:sand|beach)\b", self.wish.called[n])), None):  # a strip of it along the water, and grass behind, for trees don't stand on sand
                land.paint({at for at in self.shore if far({at}, self.sea) < 2 or far({at}, self.sea) < 3 and far({at}, self.sea) < min((far({at}, {(x, y)}) for x in range(x1, x2 + 1) for y in range(y1, y2 + 1) if (x, y) not in self.sea | self.shore), default=9)}, sand)
            if green:
                whole = max((room for room in self.rooms if room.spots & self.shore), key=lambda room: len(room.spots))
                whole.spots |= self.shore
                whole.tiles |= {(x - dx, y - dy) for x, y in self.shore for dx, dy in AROUND if self.inside(x - dx, y - dy)}
            else:
                self.rooms.append(Room("Shore", self.shore, {(x - dx, y - dy) for x, y in self.shore for dx, dy in AROUND if self.inside(x - dx, y - dy)}, ground, said="the shore"))
            self.lake = set(self.sea)
        if self.cut:
            if not gorges.dig(land, self.wish.crossing, self.cut, self.wish.solid, self.box):
                return False
            for name, head in zip(gorges.ENDS, self.cut.heads):
                self.rooms.append(Room(name, set(head), {(x - dx, y - dy) for x, y in head for dx, dy in AROUND}, self.wish.crossing.ground))
            self.reserved |= {*self.cut.tiles, *self.heads()}
            self.laid |= {edge(*a, SIDES.index((b[0] - a[0], b[1] - a[1]))) for a, b in itertools.pairwise(self.cut.tiles)}
            self.links.append((len(self.rooms) - 2, len(self.rooms) - 1))
        return all(land.fits(x, y) for x in range(max(0, x1 - 1), min(land.width, x2 + 1)) for y in range(max(0, y1 - 1), min(land.height, y2 + 1)))

    def measured(self, rect):
        """The corners of a room that has the size somebody named, along or across the area"""
        wide, deep = rect if self.deal.random() < 0.5 else rect[::-1]
        return {(x, y) for x in range(wide) for y in range(deep)}

    def along(self, room):
        """The corners of ground for one or several buildings beside a gorge: it is longer than deep, for there is less space towards the gorge"""
        wide, deep = (room["long"], room["side"]) if self.cut.near in ("north", "south") else (room["side"], room["long"])
        return {(x, y) for x in range(wide) for y in range(deep)}

    def widen(self, found, taken):
        """Lets caverns grow into the rock around them. A wall stays between two of them. found: {number: its corners}, taken: those of all rooms"""
        x1, y1, x2, y2 = self.box
        while found and len(taken) < self.wish.wide * (x2 - x1 - 1) * (y2 - y1 - 1):
            rim = {}
            for n, spots in found.items():
                for at in {(x + dx, y + dy) for x, y in spots for dx, dy in SIDES} - spots:
                    beside = sum((at[0] + dx, at[1] + dy) in spots for dx, dy in SIDES)
                    if x1 < at[0] < x2 and y1 < at[1] < y2 and all((at[0] + a, at[1] + b) in spots or (at[0] + a, at[1] + b) not in taken for a in (-1, 0, 1) for b in (-1, 0, 1)):
                        rim[at] = beside ** 1.6 * self.deal.random(), n
            for at in sorted(rim, key=rim.get, reverse=True)[:max(1, len(rim) // 5)]:
                n, near = rim[at][1], {(at[0] + a, at[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)}
                if not near & taken - found[n]:  # another one may have come closer in this round
                    found[n].add(at)
                    taken.add(at)
            if not rim:
                break

    def flood(self):
        """Lakes or chasms that open some rooms towards each other -> how many rooms lie at one"""
        shown = self.open_rooms()
        if not self.wish.gap or not shown:
            return 0
        if self.sea:  # that is water enough
            return 1
        (ground, share, _), dry = self.wish.gap, dict(self.land.corner)
        floor = set().union(*(self.rooms[n].spots for n in shown))
        free = {(x, y) for x in range(self.box[0], self.box[2] + 1) for y in range(self.box[1], self.box[3] + 1)} - floor - {c for r in self.rooms if r.extra for c in r.spots}
        beside = lambda at: {n for n in shown if any((at[0] + dx, at[1] + dy) in self.rooms[n].spots for dx, dy in SIDES)}
        for part in (1, 0.7, 0.45, 0.25):  # one that cuts a room off from all others is too large
            goal = max(2, round(part * share * (len(free) + len(floor))))
            for number in range(-(-goal // LAKE)):  # in a wide cave several ones
                self.lake |= self.grow(min(LAKE, goal - number * LAKE), ground, free - self.lake, beside, shown)
            if self.reached(ground):
                return len(set().union(*(beside(at) for at in self.lake)))
            self.land.corner, self.lake = dict(dry), set()
        return 0

    def grow(self, goal, ground, free, beside, shown):
        """One lake of about so many corners, between the rooms -> its corners"""
        lies, (x1, y1, x2, y2) = [SIDE[side] for side in self.wish.lies], self.box
        near = lambda at: sum(((at[0] - x1) / max(1, x2 - x1) if dx + dy > 0 else (x2 - at[0]) / max(1, x2 - x1)) if dx else ((at[1] - y1) if dy > 0 else (y2 - at[1])) / max(1, y2 - y1) for dx, dy in lies) / len(lies)  # 1 at that side, 0 at the other
        if lies:  # "water along the south" lay anywhere
            free = {at for at in free if near(at) > 0.6}
        starts = sorted((at for at in sorted(free) if self.stays(at, ground)), key=lambda at: (sum(sorted(far({at}, self.rooms[n].spots) for n in shown)[:3 if len(shown) > 2 else 2]) + self.deal.random() * 2, at))
        if not starts:
            return set()
        lake, touched, fits = {at := self.deal.choice(starts[:4])}, set(), {}
        self.land.paint(lake, ground)
        while len(lake) < goal:
            fits = {spot: good for spot, good in fits.items() if spot != at and far({spot}, {at}) > 2}  # only what is near the last one can have changed
            shore = {(x + dx, y + dy) for x, y in lake for dx, dy in SIDES} & free - lake
            fits |= {spot: self.stays(spot, ground) for spot in shore - fits.keys()}
            rim = sorted(spot for spot in shore if fits[spot])
            if not rim:
                break
            weights = [(1 + 2.5 * len(beside(at) - touched) + 1.2 * len(beside(at))) * sum((at[0] + dx, at[1] + dy) in lake for dx, dy in SIDES) ** 1.4 * (near(at) ** 6 if lies else 1) for at in rim]
            at = self.deal.choices(rim, weights)[0]
            self.land.paint([at], ground)
            lake.add(at)
            touched |= beside(at)
        return lake

    def reached(self, ground):
        """Can passages through the rock join all rooms, around the water?"""
        dry = {(x, y) for x in range(self.box[0], self.box[2]) for y in range(self.box[1], self.box[3]) if not any(name == ground for name, _ in self.land.corners_of(x, y))}
        todo = [min(self.rooms[self.open_rooms()[0]].tiles & dry, default=None)]
        seen = set(todo)
        while todo and todo[0]:
            x, y = todo.pop()
            new = {(x + dx, y + dy) for dx, dy in SIDES} & dry - seen
            seen |= new
            todo += new
        return all(self.rooms[n].tiles & seen for n in self.open_rooms())

    def hallway(self, hall):
        """Only ready-made rooms: a passage first, with space for all of them at its sides"""
        x1, y1, x2, y2 = self.box
        flat = self.deal.random() < (x2 - x1) / (x2 - x1 + y2 - y1)
        long, wide, low, side = (x2 - x1, y2 - y1, x1, y1) if flat else (y2 - y1, x2 - x1, y1, x1)
        room = len(self.wish.rooms) + 1
        many = min(long, max(3, (room + 1) // 2 + self.deal.randint(0, 2)))
        begin, across = low + self.deal.randint(0, long - many), side + min(wide - 1, max(0, wide // 2 + self.deal.randint(-1, 1)))
        self.trunk = [(begin + n, across) if flat else (across, begin + n) for n in range(many)]
        self.land.link(self.trunk, hall)
        return all(self.land.fits(*tile) for tile in self.trunk)

    def stays(self, at, ground):
        """May this corner get that ground? Every tile around it must still exist, and no ready-made room may stand there"""
        around = [(at[0] - dx, at[1] - dy) for dx, dy in AROUND if self.land.inside(at[0] - dx, at[1] - dy)]
        if self.reserved & set(around):
            return False
        before = self.land.corner[at]
        self.land.corner[at] = ground, before[1]
        good = all(self.land.fits(*tile) for tile in around)
        self.land.corner[at] = before
        return good

    # ---- features: ways in, cells, landmarks -----------------------------------------------
    def stand(self, entry, x, y, turns):
        """A feature that will stand there: its tiles are taken"""
        extra = {"kind": "building", "what": " > ".join(entry["path"]) + (f" #{entry['number']}" if entry["number"] else ""), "x": x, "y": y, "turns": turns}
        self.extras.append(extra)
        self.reserved |= set(self.land.covers(entry["group"], x, y, turns))
        return extra

    def in_rooms(self, group, exact=True):
        """Where it fits at the edge or in the middle of a room, without any change to the ground: [(x, y, turns, room)]. exact=False: a piece of road may come with it"""
        out = []
        for n in self.open_rooms():
            for x, y in sorted(self.rooms[n].tiles):
                for turns in range(4):
                    cover = set(self.land.covers(group, x, y, turns))
                    if all(self.inside(*t) for t in cover) and not self.reserved & cover and not self.land.group_problem(group, x, y, turns, exact=exact):
                        out.append((x, y, turns, n))
        return out

    def in_rock(self, group):
        """Where a ready-made room fits into the rock: [(x, y, turns, its openings {(tile, side): what})], each opening with free ground before it"""
        land, columns, out, ways = self.land, self.land.set.groups[group]["columns"], [], openings(self.land.set, group)
        floor = {spot for n in self.open_rooms() for spot in self.rooms[n].spots} | self.lake
        for x in range(self.box[0], self.box[2]):
            for y in range(self.box[1], self.box[3]):
                for turns in range(4):
                    cover = land.covers(group, x, y, turns)
                    if any(not self.inside(*t) or t in self.reserved or any((t[0] + a, t[1] + b) in floor for a, b in AROUND) or any(land.edges_of(*t)) for t in cover):
                        continue
                    ports = {}
                    for dx, dy, side, what in ways:
                        for _ in range(turns):
                            dx, dy = -dy, dx
                        ports[(x + dx, y + dy), (side - turns) % 4] = what
                    good = True
                    for (tile, side), what in ports.items():
                        to = tile[0] + SIDES[side][0], tile[1] + SIDES[side][1]
                        if not self.inside(*to) or to in self.reserved or to in cover:
                            good = False
                            break
                        edges = land.edges_of(*to)
                        edges[(side + 2) % 4] = what
                        good = good and land.fits(*to, edges)
                    if good:
                        out.append((x, y, turns, ports))
        return out

    def off(self, x, y, side):
        """How far a tile is from the side of the area where it should be, or from the nearest one"""
        x1, y1, x2, y2 = self.box
        dx, dy = SIDE[side] if side else (0, 0)
        ways = [x2 - 1 - x if dx > 0 else x - x1 if dx < 0 else y2 - 1 - y if dy > 0 else y - y1] if side else [x - x1, y - y1, x2 - 1 - x, y2 - 1 - y]
        return min(ways)

    def open_up(self):
        """Ways in and out, at the sides that were asked for -> how well that worked, or None"""
        worth, land = 0, self.land
        for side, kind, _ in self.wish.ways_in:
            shown = self.open_rooms()
            if self.cut and not kind and side not in SIDE and len(self.entered) < 2:  # one on each side of the gorge
                side = ACROSS[self.cut.near] if self.entered else self.cut.near
            if side not in (None, *SIDE):  # a road that comes from the north leads on to the south, and another one crosses it
                known = [self.rooms[n].name.split()[-1] for n in self.entered if n is not None and self.rooms[n].name.startswith("Way out")]
                side = {"across": ACROSS, "beside": BESIDE}.get(side, {}).get(known[0]) if known and side != "across from that" else ACROSS[known[-1]] if known else None
            first = self.rooms[shown[0]].ground if shown else None
            those = exits(land.set, self.wish.solid, kind) or exits(land.set, self.wish.solid)
            if not kind and land.set.interior and first and self.wish.called[first] not in ("floor", "stone"):  # the door of a house opens into its main room
                those = sorted(those, key=lambda e: not any(name == first for number in land.set.group_tiles[e["group"]] if number >= 0 for name, _ in land.set.tiles[number]))
            for entry in those:
                spots = self.where_in(entry["group"], side)
                if not spots:
                    continue
                cost, x, y, turns, at, rock = min(spots, key=lambda s: s[:4])
                land.paint(rock, "rock" if "rock" in self.wish.called else self.wish.solid)
                extra, cover = self.stand(entry, x, y, turns), set(land.covers(entry["group"], x, y, turns))
                self.doorsteps.append(cover)
                if isinstance(at, dict):
                    self.rooms.append(Room(entry["path"][-1], {(a + dx, b + dy) for a, b in cover for dx, dy in AROUND}, cover, ports=at, extra=extra))
                    at = len(self.rooms) - 1
                break
            else:
                cost, at = (0, None) if kind else self.border(side) if self.wish.outside else self.stub(side)
                if at is None:
                    return None
            self.entered.append(at)
            worth -= cost
        return worth

    def hidden(self, n):
        """A room that nobody comes into first"""
        return bool(HIDDEN.search(self.rooms[n].said))

    def first(self):
        """The rooms that somebody comes into first: the entrance hall, if there is one, and never a hidden one. Another way in may lead anywhere else"""
        if self.cut:
            return {n for n in self.open_rooms() if self.rooms[n].wished is not None and (len(self.entered) > 1 or self.cut.side[min(self.rooms[n].spots)] is bool(self.entered))}
        return {n for n in self.open_rooms() if ENTRANCE.search(self.rooms[n].said) and not self.entered} or {n for n in self.open_rooms() if not self.hidden(n)}

    def where_in(self, group, side):
        """Where a way in can stand, the best with the least cost: [(cost, x, y, turns, its room or its openings, corners that become rock for it)]"""
        land, spots, first = self.land, [], self.first()
        hall = not self.entered and any(ENTRANCE.search(self.rooms[n].said) for n in first)
        if openings(land.set, group):
            for x, y, turns, ports in self.in_rock(group) if closed(land.set, group, self.wish.solid) else ():
                (tile, way), = ports
                near = min((abs(tile[0] - a) + abs(tile[1] - b) for those in (*(self.rooms[n].tiles for n in self.open_rooms() if n in first), () if hall else self.trunk) for a, b in those), default=3)
                inward = SIDES[way] == tuple(-v for v in SIDE[side]) if side else True
                spots.append((self.off(x, y, side) * 1.5 + 0.6 * abs(near - 2) + (0 if inward else 2) + self.deal.random(), x, y, turns, ports, ()))
            return spots
        for x, y, turns, n in self.in_rooms(group):
            spots.append((self.off(x, y, side) + 6 * (n in self.entered) + 20 * (n not in first) + self.deal.random(), x, y, turns, n, ()))
        if not spots and "rock" in self.wish.called and self.wish.solid != "rock":  # islands: a rock at the edge of one, with the way in
            for n in self.open_rooms():
                for x, y in sorted(self.rooms[n].tiles):
                    for turns in range(4):
                        if (rock := self.rock_for(group, x, y, turns)) is not None:
                            spots.append((self.off(x, y, side) + 6 * (n in self.entered) + 20 * (n not in first) + self.deal.random(), x, y, turns, n, rock))
        return spots

    def rock_for(self, group, x, y, turns):
        """The corners that have to become rock so that a feature can stand at the edge of an island, or None"""
        land, cover, rock = self.land, self.land.covers(group, x, y, turns), set()
        if any(not self.inside(*t) or t in self.reserved for t in cover):
            return None
        for tile, number in cover.items():
            for (dx, dy), (name, _) in zip(AROUND, turned(land.set.tiles[number], turns)):
                spot = tile[0] + dx, tile[1] + dy
                if land.corner[spot][0] != name:
                    if name != "rock" or land.corner[spot][0] != self.wish.solid:
                        return None
                    rock.add(spot)
        before = dict(land.corner)
        land.paint(rock, "rock")
        around = {(a + dx, b + dy) for a, b in cover for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        good = all(land.fits(*t) for t in around if land.inside(*t)) and not land.group_problem(group, x, y, turns, exact=True)
        land.corner = before
        return rock if good else None

    def border(self, side):
        """Outdoors: an open place at the edge of the area where one walks out -> (cost, its room), or (0, None)"""
        x1, y1, x2, y2 = self.box
        spots = []
        for way in [side] if side else SIDE:
            dx, dy = SIDE[way]
            line = [(x, y2 if dy > 0 else y1) for x in range(x1 + 1, x2 - 1)] if dy else [(x2 if dx > 0 else x1, y) for y in range(y1 + 1, y2 - 1)]
            for a, b in line:
                pair = {(a, b), (a + 1, b) if dy else (a, b + 1)}
                near = min((far(pair, self.rooms[n].spots) for n in self.open_rooms()), default=9)
                if self.cut and far(pair, self.cut.band) < 2:
                    continue
                if near >= 1 and not any(far(pair, self.rooms[n].spots) < 3 for n in self.entered):
                    spots.append((abs(near - 2.5) + self.deal.random(), way, pair))
        ground = next((self.rooms[n].ground for n in self.open_rooms()), None)
        for cost, way, pair in sorted(spots, key=lambda s: (s[0], s[1], sorted(s[2]))):
            before = dict(self.land.corner)
            self.land.paint(pair, ground)
            tiles = {(x - dx, y - dy) for x, y in pair for dx, dy in AROUND if self.land.inside(x - dx, y - dy)}
            if all(self.land.fits(*t) for t in tiles) and not self.reserved & tiles:
                self.rooms.append(Room(f"Way out in the {way}", pair, tiles, ground))
                return cost, len(self.rooms) - 1
            self.land.corner = before
        return 0, None

    def stub(self, side):
        """In a tileset without a way in: a door at the edge of a room, and nothing but the end of a passage behind it -> (cost, its room), or (0, None)"""
        land, what, best, first = self.land, self.names.get("doorway") or self.names.get("door"), None, self.first()
        for n in self.open_rooms() if what else ():
            for tile in sorted(self.rooms[n].tiles - self.reserved):
                for way, (dx, dy) in enumerate(SIDES):
                    to, here, there = (tile[0] + dx, tile[1] + dy), land.edges_of(*tile), ["", "", "", ""]
                    here[way] = there[(way + 2) % 4] = what
                    if self.inside(*to) and to not in self.reserved and not any(to in room.tiles for room in self.rooms) and not any(land.edges_of(*to)) and land.fits(*tile, here) and land.fits(*to, there):
                        cost = self.off(*to, side) + 6 * (n in self.entered) + 20 * (n not in first) + (2 if side and (dx, dy) != SIDE[side] else 0) + self.deal.random()
                        if best is None or cost < best[0]:
                            best = cost, n, tile, to, way
        if best is None:
            return 0, None
        cost, n, tile, to, way = best
        land.edge[edge(*tile, way)] = what
        self.reserved.add(to)
        self.doorsteps.append({tile, to})
        return cost, n

    def settle(self):
        """The ready-made rooms, side by side near the others"""
        for n, wanted, called in ((n, room["cell"], room["called"]) for n, room in enumerate(self.wish.rooms) if "cell" in room):
            group, best = wanted["group"], None
            for x, y, turns, ports in self.in_rock(group):
                gates = [(t[0] + SIDES[s][0], t[1] + SIDES[s][1]) for t, s in ports]
                goals = [self.trunk] if self.trunk else [[(t[0] + SIDES[s][0], t[1] + SIDES[s][1]) for t, s in room.ports] if room.ports else room.tiles for room in self.rooms]
                near = min((abs(a - c) + abs(b - d) for a, b in gates for those in goals for c, d in those), default=0)
                cost = near + self.deal.random() * 1.5
                if best is None or cost < best[0]:
                    best = cost, x, y, turns, ports
            if best is None:
                return False
            _, x, y, turns, ports = best
            cover = set(self.land.covers(group, x, y, turns))
            self.rooms.append(Room(called or wanted["path"][-1], {(a + dx, b + dy) for a, b in cover for dx, dy in AROUND}, cover, ports=ports, extra=self.stand(wanted, x, y, turns), said=called or "", wished=n))
        return True

    def adorn(self):
        """Landmarks in the room they belong to. Those that find no place are told"""
        away, built = self.steps(), set()
        crowds = lambda s: 0 if self.land.set.interior else 4 * max(0, 3 - min((math.dist(a, b) for a in self.land.covers(entry["group"], *s[:3]) for b in built), default=9))  # outside there is a way between two houses
        doors = lambda entry: any(self.land.set.doors.get(number) for number in self.land.covers(entry["group"], 0, 0, 0).values())
        before = {(x + dx, y + dy) for cover in self.doorsteps for x, y in cover for dx, dy in SIDES} if self.cut else set()  # the road over the gorge begins there
        order_of = self.wish.landmarks if self.land.set.interior else sorted(self.wish.landmarks, key=lambda one: doors(one[0]) != self.wish.crowned)  # the well first, and the houses around it. On a hill the house comes first
        for number, (entry, where) in enumerate(order_of):
            spots = self.in_rooms(entry["group"])
            if not spots and isinstance(where, gorges.Spot):
                level = lambda x, y: all(self.land.corner[x + dx, y + dy] == (self.wish.crossing.ground, 0) for dx, dy in AROUND)
                spots = [spot for spot in self.in_rooms(entry["group"], False) for cover in [self.land.covers(entry["group"], *spot[:3])]
                         if all(level(*tile) for tile in cover) and not self.reserved & {
                             (x + dx, y + dy) for (x, y), number in cover.items() for (dx, dy), what in zip(SIDES, turned(self.land.set.edges[number], spot[2])) if what}]
            order = self.spot(where) if isinstance(where, gorges.Spot) else self.meant(where) if isinstance(where, roomsense.Place) else sorted(self.open_rooms(), key=(lambda n: -len(self.rooms[n].spots)) if where == "largest" else (lambda n: -away.get(n, 0)) if where == "last" else (lambda n: (self.rooms[n].name.startswith("Way out"), away.get(n, 99))))  # no well in the middle of the way in
            for n in order:
                if inside := [s for s in spots if s[3] == n and set(self.land.covers(entry["group"], *s[:3])) <= self.rooms[n].tiles - before]:
                    middle = [sum(v) / len(self.rooms[n].spots) for v in zip(*self.rooms[n].spots)]
                    aside = -1 if self.wish.outside and self.wish.ledges and (number or not self.wish.crowned) else 1  # the hill comes into the middle
                    spot = min(inside, key=lambda s: (aside * (abs(s[0] + 0.5 - middle[0]) + abs(s[1] + 0.5 - middle[1])) + crowds(s) + 0.01 * self.deal.random(), s))[:3]
                    self.stand(entry, *spot)
                    if isinstance(where, gorges.Spot):
                        gorges.at_the_door(self, entry["group"], *spot)
                    built |= {*self.land.covers(entry["group"], *spot)}
                    self.crown = self.crown if number else {*built}
                    self.built_on |= built
                    break
            else:
                name = entry["path"][-1]
                self.left.append(size[1].lower() if (size := re.fullmatch(r"(.+?) \(\d+x\d+\)", name)) else name)  # "castle": a small one may come after the plan, and then it isn't missing

    def spot(self, where):
        """The rooms for a building of a gorges.Spot: the one it was named with, or those on its side of the gorge"""
        own = [n for n, room in enumerate(self.rooms) if where.room is not None and room.wished is not None and self.wish.rooms[room.wished] is where.room]
        return own or sorted((n for n in self.open_rooms() if self.rooms[n].wished is not None and self.cut.side[min(self.rooms[n].spots)] is where.beyond), key=lambda n: -len(self.rooms[n].spots))

    def lead(self):
        """Draws a stream from one side of the area to the other, past its largest room, and a road from each way out through the middle of that room. What is in their way of the wood goes. Those that find no
        way are told"""
        wish, land, (x1, y1, x2, y2) = self.wish, self.land, self.box
        inner = [n for n in self.open_rooms() if not self.rooms[n].name.startswith("Way out")]
        if self.cut:
            if not gorges.lead(self) and ("road" in wish.led or wish.crossing.road):
                self.left.append("a road")
            self.left += ["a stream"] * ("stream" in wish.led)
            return
        if not wish.led or not inner:
            return
        main = self.rooms[max(inner, key=lambda n: (len(self.rooms[n].spots), -n))]
        (left, right), (low, high) = ((min(v), max(v)) for v in zip(*main.spots))
        rim = {(x, y) for x in range(x1, x2) for y in range(y1, y2) if x in (x1, x2 - 1) or y in (y1, y2 - 1)}
        gates = [self.rooms[n] for n in self.entered if self.rooms[n].name.startswith("Way out")]
        ways = [sorted((room.tiles & rim) - self.built_on or room.tiles & rim) for room in gates]  # a house may stand at the way out, and the road goes past it
        outs = {tile for way in ways for tile in way}
        if what := wish.led.get("stream"):
            rows = [([(x, y) for x in range(left, max(right, left + 1))], [(x1, None), (x2 - 1, None)]) for y in (low - 1, high)] + [([(x, y) for y in range(low, max(high, low + 1))], [(None, y1), (None, y2 - 1)]) for x in (left - 1, right)]
            near = lambda row: min((math.dist(row[len(row) // 2], out) for out in outs), default=0)
            for row, ends in sorted((one for one in rows if all(self.inside(*tile) and tile not in self.reserved and not any(land.edges_of(*tile)) for tile in one[0])), key=lambda one: near(one[0]) * (1 if wish.bridge else -1)):  # where people come in there is a bridge, or no water
                goals = [{tile for tile in rim if tile[0] == x or tile[1] == y} for x, y in ends]
                first, last = self.lane([row[0]], goals[0], what, main.ground, {*row, *main.tiles, *outs}), self.lane([row[-1]], goals[1], what, main.ground, {*row, *main.tiles, *outs})
                if first and last and self.lay("stream", [*reversed(first), *row[1:-1], *last[len(row) == 1:]], what, main.ground):
                    break
            else:
                self.left.append("a stream")
        if what := wish.led.get("road"):
            def middle(room):
                """The free tile next to the middle of a room, as a set, or an empty one"""
                (left, right), (low, high) = ((min(v), max(v)) for v in zip(*room.spots))
                free = [tile for tile in room.tiles - self.reserved if not any(land.edges_of(*tile)) and all(land.corner[tile[0] + dx, tile[1] + dy][0] == room.ground for dx, dy in AROUND)]
                return {*sorted(free, key=lambda tile: (math.dist(tile, ((left + right - 1) / 2, (low + high - 1) / 2)), tile))[:1]}
            net, long = set(), int(y2 - y1 > x2 - x1)
            if ways:  # they meet in the middle, and none runs beside or over another one
                sides = [SIDE_NAMES.index(room.name.split()[-1]) if len(gates) > 2 and room.name.split()[-1] in SIDE_NAMES else None for room in gates]  # at a crossroads each comes from its own side
                todo = [(starts, ((middle(main), net, side), (middle(main), net, None), (None, (), None))) for starts, side in zip(ways, sides)]
            else:  # a wood without ways out of its own: from one border to the other, through each clearing
                ends = [{tile for tile in rim - self.reserved if tile[long] == end} for end in (self.box[long], self.box[2 + long] - 1)]
                chain = [ends[0], *sorted(filter(None, (middle(self.rooms[n]) for n in inner)), key=lambda one: min(one)[long]), ends[1]]
                todo = [(starts, ((goals, net, None),)) for starts, goals in itertools.pairwise(chain)]
            for starts, tries in todo:
                for goals, shun, side in tries:
                    goals = net - {*starts} if goals is None else goals
                    way = goals and self.lane(sorted(starts), goals, what, main.ground, shun - goals - {*starts} if shun else (), side)
                    if way and self.lay("road", way, what, main.ground):
                        net |= {*way}
                        break
                else:
                    self.left.append("the rest of the road" if net else "a road")
                    break
            those = [way for kind, way in self.lanes if kind == "road"]
            if ways:  # two that meet in the middle are one
                those = [[*one, *(tile for other in those[n + 1:n + 2] for tile in other[-2::-1])] for n, one in enumerate(those) if not n % 2]
            elif those:
                those = [[*those[0], *(tile for way in those[1:] for tile in way[1:])]]
            self.lanes = [one for one in self.lanes if one[0] != "road"] + [("road", one) for one in those]

    def lane(self, starts, goals, what, ground, shun=(), by=None):
        """The best way for a road or stream over tiles, through the wood if need be -> [tiles], or None. shun: tiles it may only begin at. by: the side of the goal where it shall arrive"""
        land, solid, (x1, y1, x2, y2) = self.land, self.wish.solid, self.box

        def possible(tile, sides):
            edges = land.edges_of(*tile)
            for side in sides:
                if side is not None:
                    if edges[side] not in ("", what):
                        return False
                    edges[side] = what
            return shape([(ground if name == solid else name, high) for name, high in land.corners_of(*tile)], edges) in land.set.shapes
        wood = lambda tile: 0.3 * sum(name == solid for name, _ in land.corners_of(*tile))
        queue, seen, count = [(wood(tile), n, tile, None, (tile,)) for n, tile in enumerate(starts)], set(), len(starts)
        heapq.heapify(queue)
        while queue:
            cost, _, tile, came, way = heapq.heappop(queue)
            if tile in goals and (came is not None or len(goals) > 1) and by in (None, came) and possible(tile, [came]):
                return [*way]
            if (tile, came) in seen or tile in goals and by is not None:
                continue
            seen.add((tile, came))
            for side, (dx, dy) in enumerate(SIDES):
                to = tile[0] + dx, tile[1] + dy
                if side == came or not self.inside(*to) or to in self.reserved or to in shun or to in way or not possible(tile, [came, side]):
                    continue
                count += 1
                wet = any(name in self.wish.gaps.values() for name, _ in land.corners_of(*to))
                bend = 0.4 if came is not None and side != (came + 2) % 4 else 0
                rim = to not in goals and (to[0] in (x1, x2 - 1) or to[1] in (y1, y2 - 1))  # along the border it leads nowhere
                beside = to not in goals and any(what in land.edges_of(to[0] + a, to[1] + b) for a, b in SIDES if self.inside(to[0] + a, to[1] + b))  # two roads side by side
                heapq.heappush(queue, (cost + 1 + 0.8 * self.rough(to) + bend + wood(to) + 3 * wet + 1.5 * beside + 2 * rim, count, to, (side + 2) % 4, (*way, to)))
        return None

    def lay(self, kind, way, what, ground):
        """Draws it there: open ground first, then its tiles -> whether that worked. If not, all is as it was"""
        land, before = self.land, (dict(self.land.corner), dict(self.land.edge))
        around = {(x + dx, y + dy) for x, y in way for dx in (-1, 0, 1) for dy in (-1, 0, 1) if land.inside(x + dx, y + dy)}
        wood = {(x + dx, y + dy) for x, y in way for dx, dy in AROUND if land.corner[x + dx, y + dy][0] == self.wish.solid}
        while free := next((spot for spot in sorted(wood) if self.stays(spot, ground)), None):
            land.paint([free], ground)
            wood.discard(free)
        land.link(way, what)
        if wood or not all(land.fits(*tile) for tile in around):
            land.corner, land.edge = before
            return False
        self.laid |= land.edge.keys() - before[1].keys()
        self.lanes.append((kind, way))
        return True

    def heighten(self):
        """Raises ground in the wide caverns: a ledge to look down from, with a slope that one can walk up. Only a tileset with such a slope has them"""
        land, wish, many = self.land, self.wish, self.wish.ledges
        if many is None:
            many = max(1, round((self.box[2] - self.box[0]) * (self.box[3] - self.box[1]) / 110)) if wish.wide else 0
        slope = lambda ground, side, what="": shape(tuple((ground, int(corner not in (side, (side + 1) % 4))) for corner in range(4)), tuple(what if edge in (side, (side + 2) % 4) else "" for edge in range(4)))  # its foot is on this side
        rises = lambda what: {n for n in wish.floors if land.set.heights and any(tilesense.climbs(land.set, look) for look, _ in land.set.shapes.get(slope(n, 2, what), ()))}
        grounds, road = rises("") if many else set(), ""
        if wish.ledges and not grounds and wish.lines.get("road"):  # all of its slopes are cliffs, but a road leads up
            grounds, road = rises(wish.lines["road"]), wish.lines["road"]
        for _ in range(many if grounds else 0):
            house = self.crown if wish.outside and wish.crowned and not self.ledges else set()  # "a hill, a tower": it stands on top
            taken = {(x + a, y + b) for x, y in self.reserved - house for a in (-1, 0, 1) for b in (-1, 0, 1)}  # not right before a gate, stairs or something to see
            low = {spot for n in self.open_rooms() for spot in self.rooms[n].spots if land.corner[spot][0] in grounds and land.corner[spot][1] == 0}
            for found in self.room_for_a_hill(house, low, taken):
                if self.lifted(*self.deal.choice(found), house, slope, grounds, road) or road and any(self.lifted(*one, house, slope, grounds, road) for one in self.deal.sample(found, min(len(found), 12))):
                    break
                if not road:
                    return self.no_hill(grounds)
            else:
                break
        self.no_hill(grounds)

    def rise_between(self, far=False):
        """Hills or mountains around the clearings: the ground between them goes up as cliffs, as high as the tileset can, and everything that one walks on stays where it is. far: also away from the gaps in the trees through which one gets from one clearing to the next"""
        land, wish = self.land, self.wish
        if not wish.among or not land.set.heights:
            return
        walked = {tile for room in self.rooms for tile in room.tiles} | self.reserved | {tile for _, way in self.lanes for tile in way if len(tile) == 2}
        green = {spot for spot, (name, _) in land.corner.items() if far and name in wish.floors}
        free = lambda spot: all(tile not in walked and not any(land.edges_of(*tile)) and not {(tile[0] + a, tile[1] + b) for a in (0, 1) for b in (0, 1)} & green for tile in around(spot) if self.inside(*tile))
        around = lambda spot: [(spot[0] - a, spot[1] - b) for a in (0, 1) for b in (0, 1)]
        flat = {n for n in wish.floors if any(high for look in land.set.shapes for name, high in look[0] if name == n)}  # the trees of most tilesets grow only on low ground: what rises is bare
        for high, ground in itertools.product(range(1, wish.among + 1), sorted(flat)):
            ring = lambda spot: all(land.corner.get((spot[0] + a, spot[1] + b), (0, high - 1))[1] >= high - 1 for a in (-1, 0, 1) for b in (-1, 0, 1))  # no cliff of two levels in one
            up = {spot: land.corner[spot] for spot in land.corner if land.corner[spot][1] == high - 1 and free(spot) and ring(spot)}
            while up:
                land.corner |= dict.fromkeys(up, (ground, high))
                wrong = {tile for spot in up for tile in around(spot) if 0 <= tile[0] < land.width and 0 <= tile[1] < land.height and not land.fits(*tile)}
                if not wrong:
                    break
                land.corner |= up
                lost = {(x + a, y + b) for x, y in wrong for a in (0, 1) for b in (0, 1)} & up.keys()
                up = {spot: was for spot, was in up.items() if spot not in set(self.deal.sample(sorted(lost), (len(lost) + 1) // 2))}  # not all of them, or nothing is left
            self.risen = self.risen or bool(up)

    def no_hill(self, grounds):
        """Tells of those that found no place"""
        wish = self.wish
        if wish.ledges and len(self.ledges) < wish.ledges:
            self.left += ["a ledge" if grounds else "a ledge, this tileset has no slope to walk up"] * (wish.ledges - len(self.ledges) if grounds else 1)

    def room_for_a_hill(self, house, low, taken):
        """Yields what can be raised, the best first: [(its corners, its tiles and those of its slopes)] of one size. house: the tiles of what stands on it, low: the corners that may rise, taken: tiles that stay free"""
        wish, land = self.wish, self.land
        if house and (found := self.under(house, low, taken)):
            yield found
        for wide, deep in ((5, 4), (4, 5), (4, 4)) * bool(wish.outside and wish.crowned) + ((4, 3), (3, 4), (3, 3), (3, 2), (2, 3), (2, 2)):
            found = []
            for x, y in sorted(low):
                if all((x + a, y + b) in low for a in range(-1, wide + 1) for b in range(-1, deep + 1)):
                    tiles = {(x + a, y + b) for a in range(-1, wide) for b in range(-1, deep)}
                    if not tiles & (taken | house) and all(self.inside(*t) and not any(land.edges_of(*t)) for t in tiles):
                        found.append(({(x + a, y + b) for a in range(wide) for b in range(deep)}, tiles))
            if found:
                yield found

    def lifted(self, top, tiles, house, slope, grounds, road):
        """Raises this piece of ground, with a way up -> whether that worked. If not, all is as it was. slope(ground, side): what a slope looks like, road: what has to lead up, or "" """
        land = self.land
        land.set_heights(dict.fromkeys(top, 1))
        for spot in self.deal.sample(sorted(top), len(top)) if len(top) > 6 else ():  # no plain rectangle
            if sum((spot[0] + dx, spot[1] + dy) in top for dx, dy in SIDES) == 2 and not {(spot[0] - dx, spot[1] - dy) for dx, dy in AROUND} & house:
                land.set_heights({spot: 0})
                if all(land.fits(*tile) for tile in tiles):
                    top = top - {spot}
                    break
                land.set_heights({spot: 1})
        ways = [(tile, side) for tile in sorted(tiles) for side in range(4) if shape(land.corners_of(*tile), land.edges_of(*tile)) in {slope(n, side) for n in grounds}]
        fits = all(land.fits(*tile) for tile in tiles)
        way = self.deal.choice(ways) if ways and not road else self.road_up(ways, road) if ways and fits else None
        if not way or not fits:
            land.set_heights(dict.fromkeys(top, 0))
            return False
        self.reserved |= tiles
        self.ledges.append((top, *way))
        return True

    def under(self, house, low, taken):
        """Ground to raise below a house, with as much space around it as there is -> [(its corners, its tiles and those of its slopes)], at most one. house: its tiles, low: the corners that may rise"""
        (x1, x2), (y1, y2) = ((min(v), max(v) + 1) for v in zip(*house))
        for west, south, east, north in sorted(itertools.product((1, 0), repeat=4), key=sum, reverse=True)[:5]:  # one side may lack it
            left, right, down, up = x1 - west, x2 + east, y1 - south, y2 + north
            tiles = {(x, y) for x in range(left - 1, right + 1) for y in range(down - 1, up + 1)}
            if all((x, y) in low for x in range(left - 1, right + 2) for y in range(down - 1, up + 2)) and not tiles & taken and all(self.inside(*t) and not any(self.land.edges_of(*t)) for t in tiles):
                return [({(x, y) for x in range(left, right + 1) for y in range(down, up + 1)}, tiles)]
        return []

    def road_up(self, ways, what):
        """Leads a short piece of road up one of these slopes: [(its tile, the side its foot is on)] -> that one, or None"""
        land = self.land
        for (x, y), side in self.deal.sample(ways, len(ways)):
            (dx, dy), before = SIDES[side], dict(land.edge)
            those = [(x + dx, y + dy), (x, y), (x - dx, y - dy)]
            if self.inside(*those[0]) and not {*those} & self.reserved and not any(any(land.edges_of(*tile)) for tile in those):
                land.link(those, what)
                if all(land.fits(*tile) for tile in those):
                    self.reserved |= {those[0]}
                    self.laid |= land.edge.keys() - before.keys()
                    return (x, y), side
                land.edge = before
        return None

    # ---- ways between the rooms --------------------------------------------------------------
    def plan_links(self):
        """Which open rooms are joined: all of them, the near ones first, and some loops -> (needed, loops)"""
        those = self.open_rooms()
        pairs = sorted((far(self.rooms[a].spots, self.rooms[b].spots) + self.deal.random() * 1.2, a, b) for a in those for b in those if b < a and self.together(a, b))
        if self.wish.line and not self.cut and len(those) > 2:  # one after the other, from the way in
            start = next((n for n in self.entered if n in those), None)
            if start is None:
                start = min(those, key=lambda n: min((far(self.rooms[n].spots, self.rooms[e].spots) for e in self.entered), default=0))
            at, left, links = start, set(those) - {start}, []
            while left:
                to = min(left, key=lambda n: far(self.rooms[at].spots, self.rooms[n].spots) + self.deal.random())
                links.append((at, to))
                left.discard(to)
                at = to
            return links, []
        group, links, rest = {n: n for n in those}, [], []
        def root(n):
            while group[n] != n:
                n = group[n]
            return n
        for off, a, b in pairs:
            if root(a) != root(b):
                group[root(a)] = root(b)
                links.append((a, b))
            elif off < 5.5:
                rest.append((a, b))
        return links, rest[:round(self.wish.loops * len(those) + self.deal.random() * 0.7)]

    def span(self, bridge):
        """The bridge that was asked for, over the lake or chasm between two rooms -> the two, or None"""
        if not (self.wish.bridge and bridge and self.lake):
            return None
        shown = self.open_rooms()
        for a, b in sorted(((a, b) for a in shown for b in shown if b < a), key=lambda p: far(self.rooms[p[0]].spots, self.rooms[p[1]].spots)):
            if self.way(a, [b], bridge, bridge):
                self.bridged = True
                return a, b
        return None

    def join(self, hall, door, bridge):
        """Leads passages from room to room -> True if one can go everywhere"""
        spanned, (links, more) = self.span(bridge), self.plan_links()
        for a, b in [*links, *more]:
            if {a, b} != set(spanned or ()):
                self.way(a, [b], hall, door)
        ready = [n for n, room in enumerate(self.rooms) if room.extra and room.ports]
        for n in ready:  # each opening leads into the nearest passage or room
            others = [m for m in range(len(self.rooms)) if m != n and (not self.rooms[m].extra or not self.open_rooms())]
            halls = [m for m in others if n in self.entered[:1] and ENTRANCE.search(self.rooms[m].said)]
            for gate in sorted(self.rooms[n].ports):
                if not self.land.edge.get(edge(*gate[0], gate[1])) and not (halls and self.way(n, halls, hall, door, gate=gate)) and not self.way(n, others, hall, door, passages=True, gate=gate):
                    return False
        for n in range(len(self.rooms)):  # one that is still alone: to any other room
            reach = self.steps()
            if n not in reach and not self.way(n, list(reach), hall, door):
                return False
        return len(self.steps()) == len(self.rooms)

    def way(self, a, goals, hall, door, passages=False, gate=None):
        """Leads a passage from one room to the nearest of others. At the rooms it can be a doorway. passages: one that is there already will do. gate: only from this
        opening of a ready-made room -> True if there is one"""
        land, mine, theirs = self.land, self.rooms[a], [self.rooms[n] for n in goals]
        ends = {tile for room in theirs for tile in room.tiles}
        met = {t for x, y, way in land.edge for t in ((x, y), (x, y - 1) if way == "h" else (x - 1, y)) if self.inside(*t)} - {t for room in self.rooms for t in room.tiles} if passages else set()
        gates = {port: what for room in (mine, *theirs) for port, what in room.ports.items() if gate in (None, port) or room is not mine}
        others = {tile for n, room in enumerate(self.rooms) if n != a and n not in goals and not room.extra for tile in room.tiles}
        twist = 1.6 if self.wish.maze else 0.7 if self.wish.natural else 0.1
        ready = {tile for room in self.rooms if room.extra and room.ports for tile in room.tiles}

        def possible(tile, sides):
            if tile in ready:  # the feature brings its own opening
                return all(side is None or (tile, side) in gates for side, _ in sides)
            edges = land.edges_of(*tile)
            for side, what in sides:
                if side is not None:
                    if edges[side] not in ("", what, hall, door):
                        return False
                    edges[side] = edges[side] or what
            return land.fits(*tile, edges)
        starts = sorted(tile for tile in mine.tiles - ends if tile not in self.reserved or tile in ready)
        queue, seen, count = [(0, n, tile, None, "", ((tile, None, ""),)) for n, tile in enumerate(starts)], set(), len(starts)
        while queue:
            cost, _, tile, came, brought, way = heapq.heappop(queue)
            if (tile in ends or tile in met) and came is not None:
                if possible(tile, [(came, brought)]):
                    for (at, _, _), (_, side, what) in zip(way, way[1:]):
                        land.edge.setdefault(edge(*at, side), what)
                    return True
                continue
            if (tile, came) in seen:
                continue
            seen.add((tile, came))
            for side, (dx, dy) in enumerate(SIDES):
                to = tile[0] + dx, tile[1] + dy
                back = (side + 2) % 4
                if side == came or not self.inside(*to) or to in mine.tiles or any(to == t for t, _, _ in way) or to in self.reserved and (to, back) not in gates or tile in ready and (tile, side) not in gates:
                    continue
                what = gates.get((tile, side)) or gates.get((to, back)) or land.edge.get(edge(*tile, side)) or (door if came is None or to in ends else hall)
                if not possible(tile, [(came, brought), (side, what)]):
                    continue
                there = bool(land.edge.get(edge(*tile, side)))
                bend = (0.1 if self.wish.natural else 0.5) if came is not None and side != (came + 2) % 4 else 0
                count += 1
                heapq.heappush(queue, (cost + (0.35 if there else 1) + bend + (2.5 if to in others else 0) + twist * self.rough(to), count, to, back, what, (*way, (to, side, what))))
        return False

    def rough(self, tile):
        """The same rock is always equally hard, so that passages wind their way around it"""
        return (zlib.crc32(f"{tile}{self.seed}".encode()) & 1023) / 1023

    def strips(self, bridge=None):
        """Without corridors in the tileset: passages of open ground through the rock -> True if one can go everywhere"""
        spanned, (links, more) = self.span(bridge), self.plan_links()
        land, solid, (x1, y1, x2, y2) = self.land, self.wish.solid, self.box
        gap = self.wish.gap[0] if self.wish.gap else None
        for a, b in [*links, *more]:
            if {a, b} == set(spanned or ()):
                continue
            goal, ground = self.rooms[b].spots, self.rooms[a].ground
            queue, seen, count = [(0, n, at, (at,)) for n, at in enumerate(sorted(self.rooms[a].spots))], set(), len(self.rooms[a].spots)
            while queue:
                cost, _, at, way = heapq.heappop(queue)
                if at in goal:
                    wide = [spot for spot in way if land.corner[spot][0] == solid]
                    if not self.wish.maze:  # two corners wide, where there is room
                        wide += [(x + 1, y) if self.rough((x, y)) < 0.5 else (x, y + 1) for x, y in wide]
                    for spot in wide:
                        if x1 < spot[0] < x2 and y1 < spot[1] < y2 and land.corner[spot][0] == solid and self.stays(spot, ground):  # stays sees bridges, too
                            land.paint([spot], ground)
                    self.links.append((a, b))
                    break
                if at in seen:
                    continue
                seen.add(at)
                for dx, dy in SIDES:
                    to = at[0] + dx, at[1] + dy
                    if to in seen or not (x1 < to[0] < x2 and y1 < to[1] < y2 or to in goal) or land.corner[to][0] == gap or land.corner[to][0] == solid and not self.stays(to, ground):
                        continue
                    count += 1
                    heapq.heappush(queue, (cost + (0.4 if land.corner[to][0] != solid else 1) + self.rough(to), count, to, (*way, to)))
        return len(self.steps()) == len(self.rooms)

    def joined(self):
        """{room: the rooms one comes to from there without passing another one}, from the passages that are planned now"""
        net = {}
        def root(t):
            net.setdefault(t, t)
            while net[t] != t:
                t = net[t]
            return t
        for x, y, way in self.land.edge.keys() - self.laid:
            here, there = (x, y), (x, y - 1) if way == "h" else (x - 1, y)
            if self.inside(*here) and self.inside(*there):
                # a room is not a passage: its tiles are told apart by the side they are entered from
                a, b = ((here, 2 if way == "h" else 3) if here in self.at else here), ((there, 0 if way == "h" else 1) if there in self.at else there)
                net[root(a)] = root(b)
        nets = {}
        for key in list(net):
            if isinstance(key[0], tuple):
                nets.setdefault(root(key), set()).update(self.at[key[0]])
        out = {n: set() for n in range(len(self.rooms))}
        for those in nets.values():
            for n in those:
                out[n] |= those - {n}
        for a, b in self.links:
            out[a].add(b)
            out[b].add(a)
        return out

    def steps(self):
        """How many passages away from the way in each room is"""
        self.at = {}
        for n, room in enumerate(self.rooms):
            for tile in room.tiles:
                self.at.setdefault(tile, set()).add(n)
        near, start = self.joined(), self.entered[0] if self.entered else 0
        out, todo = {start: 0}, [start]
        for at in todo:
            for other in sorted(near[at]):
                if other not in out:
                    out[other] = out[at] + 1
                    todo.append(other)
        return out

    def meant(self, place):
        """The rooms that these words mean, now that one can walk through all of them: [their places in self.rooms]"""
        order = ordered(self)
        return [order[number - 1] for number in numbers_of(place, meant_in(self, order))]

    def name_said(self, n):
        """What the user said for a room of the plan, "" if they only counted it"""
        return self.wish.rooms[self.rooms[n].wished]["said"] if self.rooms[n].wished is not None else ""

    def behind(self):
        """The rooms that shall lie behind another one: [(the room, that one, whether one comes to it later)]"""
        asked, out = self.wish.rooms, []
        for n, room in enumerate(self.rooms):
            if room.wished is not None and (front := asked[room.wished].get("after")):
                steps = self.steps()
                out += [(room, other, steps.get(n, 99) > steps.get(m, 99)) for m, other in enumerate(self.rooms) if other.wished not in (None, room.wished) and asked[other.wished]["said"] == front][:1]
        return out

    def sided(self):
        """The rooms that shall lie on one side of whoever comes in: [(its place in self.rooms, "left", whether it lies there)]"""
        asked = [(n, hit["side"]) for n, room in enumerate(self.rooms) if self.wish.set.interior and not room.extra and (hit := roomsense.ON_A_SIDE.search(self.name_said(n)))]
        if not asked or not self.entered:
            return []
        those = {n: set(room.tiles) for n, room in enumerate(self.rooms)}
        begins = self.doorsteps[0] if self.doorsteps else those[self.entered[0]]
        start = tuple(sum(v) / len(begins) + 0.5 for v in zip(*begins))
        return [(n, side, leftright.room_side(those, start, n) == side) for n, side in asked]

    def trade(self):
        """Rooms on the same ground trade their places: one that was asked for in one place goes there, "the last chamber is a prison", and a guard room makes way for a king on his throne"""
        asked, done = self.wish.rooms, set()

        def swap(one, other):
            if one.ground != other.ground or one.extra or other.extra or None in (one.wished, other.wished) or {one.wished, other.wished} & done or {"feature", "side", "rect"} & {*asked[one.wished], *asked[other.wished]}:
                return
            for key in ("name", "said", "kind", "wished"):
                mine, its = getattr(one, key), getattr(other, key)
                setattr(one, key, its), setattr(other, key, mine)
        for number in [room.wished for room in self.rooms if room.wished is not None and not room.extra and asked[room.wished].get("at")]:
            room, there = next(room for room in self.rooms if room.wished == number), [self.rooms[n] for n in self.meant(asked[number]["at"])]
            if there and room not in there:
                swap(room, there[0])
            done.add(number)
        for n, side, right in self.sided():
            if not right and self.rooms[n].wished not in done:
                for m, other in enumerate(self.rooms):
                    if m != n and other.wished not in {None, self.rooms[n].wished} | done and 0.6 < len(other.spots) / max(1, len(self.rooms[n].spots)) < 1.7 and not roomsense.ON_A_SIDE.search(self.name_said(m)):
                        swap(self.rooms[n], other)
                        if {k: ok for k, _, ok in self.sided()}.get(m):
                            done.add(other.wished)
                            break
                        swap(self.rooms[n], other)  # there it lies no better
        for room in self.in_the_way():
            kept = {n for place, _ in self.wish.hints for n in self.meant(place)}
            if free := [other for n, other in enumerate(self.rooms) if n not in kept and not other.kind and other.ground == room.ground and other.wished is not None]:
                swap(room, min(free, key=lambda other: abs(math.log2(len(other.spots) / len(room.spots)))))

    def in_the_way(self):
        """The rooms with a name that lie where something else was meant: a guard room where the king has his throne"""
        there = {n: hint for place, hint in self.wish.hints for n in self.meant(place)}
        return [room for n, hint in there.items() if (room := self.rooms[n]).kind and room.wished is not None and not self.wish.rooms[room.wished].get("at") and interiors.recipe_of(room.kind) is not interiors.recipe_of(hint)]

    def fitting(self):
        """How far the rooms that were asked for in one place are from the size they should have, in doublings"""
        return sum(abs(math.log2(len(room.spots) / (sum(those) / len(those)))) for room in self.rooms if room.wished is not None and not room.extra and self.wish.rooms[room.wished].get("at") and (those := usual(self.wish.rooms[room.wished])))

    def right(self):
        """Whether each room and each way that was asked for in one place is there: "the last chamber is a prison", "stairs down in the last chamber" -> [(what it is, its Place, whether it is right)]"""
        asked, ways = self.wish.rooms, [(at, kind, place) for at, (_, kind, place) in zip(self.entered, self.wish.ways_in) if place]
        near = self.joined() if ways else {}
        out = [(room.name, asked[room.wished]["at"], n in self.meant(asked[room.wished]["at"])) for n, room in enumerate(self.rooms) if room.wished is not None and asked[room.wished].get("at")]
        out += [(room.name, roomsense.Place("", "", "", f"behind the {front.name.lower()}", "", ""), right) for room, front, right in self.behind()]
        out += [(self.rooms[n].name, roomsense.Place("", "", "", f"on the {side}", "", ""), right) for n, side, right in self.sided()]
        return out + [(f"the way {kind or 'out'}", place, bool({at, *(near[at] if self.rooms[at].extra else ())} & {*self.meant(place)})) for at, kind, place in ways]

    def worth(self, entered, shores):
        """Which plan is the better one: it uses the space, the way to its end is long enough, rooms open to the lake, and no passage is endless"""
        x1, y1, x2, y2 = self.box
        xs, ys = [x for r in self.rooms for x, _ in r.spots], [y for r in self.rooms for _, y in r.spots]
        spread = (max(xs) - min(xs) + 2) * (max(ys) - min(ys) + 2) / max(1, (x2 - x1) * (y2 - y1))
        passages = len([e for e in self.land.edge if self.inside(e[0], e[1])])
        return (12 * sum(right for *_, right in self.right()) - 6 * len(self.in_the_way()) - 2 * self.fitting() + 6 * spread - 1.2 * max(0, passages / len(self.rooms) - 3) + 0.5 * max(self.steps().values()) + 0.35 * entered + 1.5 * min(shores, 3) + 3 * self.bridged - (12 if self.cut else 4) * len(self.left)
                + self.stately() - 4 * self.aside_first() - 6 * max(0, min((self.steps().get(n, 9) for n in self.open_rooms() if ENTRANCE.search(self.rooms[n].said)), default=0) - 1) + 4 * sum(math.log2(1 + self.steps().get(n, 0)) for n in range(len(self.rooms)) if self.hidden(n)))

    def aside_first(self):
        """How many of the rooms at a side one has to go through before any other: of "a hall, a kitchen on the left" the hall comes first"""
        aside, steps = {n for n, *_ in self.sided()}, self.steps()
        first = min((steps.get(n, 99) for n, room in enumerate(self.rooms) if n not in aside and not room.extra), default=99) if aside else 0
        return sum(steps.get(n, 99) < first for n in aside) if first < 99 else 0

    def stately(self):
        """Who enters a hall sees its end before them: a way in lies in the middle of its short side"""
        out = []
        for room in self.rooms:
            if room.spots and not room.extra and room.kind and USUAL[0][0].search(room.kind):
                (left, right), (low, high) = ((min(v), max(v)) for v in zip(*room.spots))
                ways = [(sum(a for a, _ in those) / len(those) + 0.5, sum(b for _, b in those) / len(those) + 0.5) for those in self.doorsteps]
                ways += [(x + 0.5 + dx / 2, y + 0.5 + dy / 2) for x, y in room.tiles for (dx, dy), what in zip(((0, 1), (1, 0), (0, -1), (-1, 0)), self.land.edges_of(x, y)) if what]
                best = 0
                for x, y in ways:
                    east, north = x - (left + right) / 2, y - (low + high) / 2
                    if abs(east) - (right - left) / 2 < 1.6 and abs(north) - (high - low) / 2 < 1.6:  # it opens into this room
                        ends = abs(east) - (right - left) / 2 > abs(north) - (high - low) / 2  # at the east or west side
                        best = max(best, (4 if (right - left >= high - low) == ends or right - left == high - low else 1) - 1.5 * abs(north if ends else east))
                out.append(best)
        return sum(out) / max(1, len(out))


def plan(land, words, box=None):
    """Draws rooms into a Land -> Planned. box: corners x1, y1, x2, y2"""
    key = land.set.file, tuple(land.set.haks), " ".join(words.lower().split()), tuple(box or ()), land.size, tuple(sorted(land.corner.items())), tuple(sorted(land.edge.items())), tuple(sorted(land.fixed.items()))
    if key not in LAST:  # what was tried is made right after that
        made = drawn(land, words, box)
        LAST.clear()
        LAST[key] = made, dict(land.corner), dict(land.edge)
    made, corner, edges = LAST[key]
    land.corner, land.edge = dict(corner), dict(edges)
    return copy.deepcopy(made)


LAST = {}
OPEN_ENDS = "Way out", *gorges.ENDS  # places that one only passes: nothing is put there
HIDDEN = re.compile(r"\b(?:hidden|secret|concealed)\b")
BEHIND = re.compile(rf"\s*\b(?:right |directly |just )?(?:behind|beyond|after) (?:it|that(?: one)?|(?P<what>(?:the|its) (?:[a-z'’-]+ ){{0,3}}?{roomsense.NOUN}))$")  # "a hall behind it"


def drawn(land, words, box):
    tileset = land.set
    x1, y1, x2, y2 = [int(v) for v in box] if box else (0, 0, land.width, land.height)
    x1, x2, y1, y2 = max(0, min(x1, x2)), min(land.width, max(x1, x2)), max(0, min(y1, y2)), min(land.height, max(y1, y2))
    if x2 - x1 < 2 or y2 - y1 < 2:
        raise ValueError("Rooms need at least 2 x 2 tiles")
    if stands := sorted({name for (x, y), name in land.fixed.items() if x1 <= x < x2 and y1 <= y < y2}):
        all_that = sorted({*map(tuple, land.remove), *land.one_tile_each(x1, y1, x2, y2)})  # with what goes already: a small model sent only what was named last, and got the rest as the next answer, in turns
        raise ValueError(f"{', '.join(stands)} stands there. If these rooms are to go, the steps are {json.dumps([{'do': 'remove', 'tiles': all_that}, {'do': 'rooms', 'what': words}])}. Else give a box without buildings and features")
    wish, names = Wish(words, tileset, (x2 - x1) * (y2 - y1)), {}
    for what in tileset.crossers:
        names[what.lower()] = names[tileset.called.get(what.lower(), what).lower()] = what.lower()
    hall = (names.get("tracks") if wish.tracks else None) or names.get("corridor")
    door = names["doorway"] if not wish.natural and names.get("doorway") else hall
    space, many = (x2 - x1 - 1) * (y2 - y1 - 1), len(wish.rooms)
    if many > max(1, space / 2.4):
        raise ValueError(f"{many} rooms don't fit into {x2 - x1} x {y2 - y1} tiles, only about {max(1, int(space / 3.2))} do. Ask for fewer, or make the area larger")
    if wish.over:  # bridges are the passages
        hall = door = names.get("bridge")
    start, seed = (dict(land.corner), dict(land.edge)), f"{' '.join(words.lower().split())}|{x1},{y1},{x2},{y2}|{land.width}x{land.height}"
    drafts, picky = [], sum(1 for room in wish.rooms if room.get("at") or room.get("after") or tileset.interior and roomsense.ON_A_SIDE.search(room["said"])) + sum(1 for *_, place in wish.ways_in if place) + len(wish.hints)
    for number in range(TRIES * (2 if picky else 1)):
        key = f"{seed}|{number}"
        draft = Draft(land, wish, (x1, y1, x2, y2), random.Random(zlib.crc32(key.encode())), key, names)
        land.corner, land.edge = dict(start[0]), {e: w for e, w in start[1].items() if not (x1 <= e[0] < x2 and y1 <= e[1] < y2)}
        if not draft.pack() or hall and not draft.open_rooms() and not draft.hallway(hall):
            continue
        shores = draft.flood()
        if (entered := draft.open_up()) is None or not draft.settle():
            continue
        plain_edges = dict(land.edge)
        if not (hall and draft.join(hall, door, names.get("bridge"))):
            land.edge = plain_edges
            draft.bridged = False
            if hall and not wish.over or not draft.strips(names.get("bridge")):
                continue
        if any(not land.fits(x, y) for x in range(x1, x2) for y in range(y1, y2)):  # a ready-made room comes later: until then its place needs a tile, too
            continue
        if picky:
            draft.trade()
        draft.adorn()
        drafts.append((draft.worth(entered, shores), -number, draft, dict(land.corner), dict(land.edge)))
        if len(drafts) >= (KEPT if land.width * land.height <= 300 else KEPT // 2) and (not picky or any(all(right for *_, right in one[2].right()) and not one[2].in_the_way() for one in drafts)) and (not wish.crossing or any(not one[2].left for one in drafts)):
            break
    drafts.sort(key=lambda d: d[:2], reverse=True)
    crossed = wish.bridge and wish.led.get("stream") and wish.led.get("road") and not wish.crossing  # a plan whose road leads over the stream comes first, else the bridge would lie elsewhere
    for less, (_, _, draft, corner, edges) in itertools.product(((), ("a road",), None) if wish.crossing else ("a bridge and all", "a bridge", "all", None) if crossed else ("all", None) if wish.led else (None,), drafts):
        land.corner, land.edge = dict(corner), dict(edges)
        before = list(draft.left), list(draft.lanes), set(draft.laid)
        draft.lead()
        if less in ("a bridge and all", "a bridge") and not land.crossings() or less in ("a bridge and all", "all") and len(draft.left) > len(before[0]) or wish.crossing and less is not None and {*draft.left} - {*less}:  # over a gorge another plan may have all of it, or at least each building: whoever puts one down later may take the ground of the bridge
            draft.left, draft.lanes, draft.laid = before
            continue
        rooms, flat, left = {number: set(draft.rooms[n].tiles) for number, n in enumerate(ordered(draft), 1)}, dict(land.corner), list(draft.left)
        draft.heighten()
        built, passages = as_built(land, draft)
        if draft.cut and not gorges.only_way(land, draft, rooms, as_built):  # somebody gets down into it, or around it
            continue
        above = {len(rooms) + number: {(x, y) for x, y in top if {(x + 1, y), (x, y + 1), (x + 1, y + 1)} <= top} for number, (top, _, _) in enumerate(draft.ledges, 1)}
        if draft.ledges and tilesense.cut_off(built, tileset, *land.size, rooms | above):  # in the way, or nobody gets up
            land.corner, draft.ledges, draft.left, above = flat, [], left + ["a ledge"] * bool(wish.ledges), {}
            built, passages = as_built(land, draft)
        for far in (False, True) if wish.among else ():  # the cliffs stand close, but where that cuts a room off they keep away from every gap in the trees
            low, told_of = dict(land.corner), list(draft.left)
            draft.rise_between(far)
            risen = as_built(land, draft)
            if draft.risen and not tilesense.cut_off(risen[0], tileset, *land.size, rooms | above):
                built, passages = risen
                break
            land.corner, draft.risen, draft.left = low, False, told_of
        else:
            draft.left += ["the mountains" if wish.among > 1 else "the hills"] * bool(wish.among)
        if not tilesense.cut_off(built, tileset, *land.size, rooms):
            order = ordered(draft)
            more, lost, hints = asked_there(draft, order)
            bare = {number for place in wish.bare for number in (rooms if place is True else numbers_of(place, meant_in(draft, order)))}
            bare |= {number for number, n in enumerate(order, 1) if draft.rooms[n].wished is not None and (wish.rooms[draft.rooms[n].wished].get("bare") or EMPTY.search(wish.rooms[draft.rooms[n].wished]["said"]))}
            strewn = wish.strewn_over(rooms, bare, {number for number, n in enumerate(order, 1) if draft.rooms[n].name.startswith(OPEN_ENDS)}) if wish.strewn else {}
            kinds = {number: Kind(draft.rooms[n].said, bool(draft.rooms[n].extra), (*wish.there(draft.rooms[n].wished, more.get(number, ())), *strewn.get(number, ())), draft.rooms[n].kind or hints.get(number, "") or draft.rooms[n].wished is not None and wish.rooms[draft.rooms[n].wished].get("hint") or "", number in bare or draft.rooms[n].name.startswith(OPEN_ENDS), wish.about, (*wish.place,), draft.name_said(n) or draft.rooms[n].name * draft.rooms[n].name.startswith(gorges.ENDS)) for number, n in enumerate(order, 1)}
            for tile in gorges.broken_down(land, draft) if draft.cut else ():
                passages.pop(tile, None)
            first = draft.rooms[order[0]]  # outdoors the way in is a room by itself, and has no door
            return Planned(told(draft, order, lost), draft.extras, rooms, doors(draft), draft.doorsteps[0] if draft.doorsteps else set(rooms[1]) if first.name.startswith("Way out") else set(), passages, kinds)
    land.corner, land.edge = start
    raise ValueError(f"No plan worked out in {x2 - x1} x {y2 - y1} tiles. Ask for fewer or smaller rooms, one way in, or a larger area")


def as_built(land, draft):
    """-> (the tiles of an area with this plan, its stairs and ready-made rooms in place, each with the look that leaves least way, {tile: the looks it may have})"""
    trial = copy.copy(land)
    trial.corner, trial.edge, trial.fixed, trial.looks = dict(land.corner), dict(land.edge), dict(land.fixed), dict(land.looks)
    for extra in draft.extras:
        trial.put(tilebook.find(land.set, extra["what"])[0]["group"], extra["x"], extra["y"], extra.get("turns", 0))
    looks, passages = {}, {}
    for x, y in trial.tiles():
        fits = land.set.shapes.get(shape(trial.corners_of(x, y), trial.edges_of(x, y)), ())
        if (x, y) not in trial.fixed and len(fits) > 1:
            good = tilesense.open_ones(land.set, tuple(fits))
            if (draft.ledges or draft.risen) and len({high for _, high in trial.corners_of(x, y)}) > 1:
                cliffs = [look for look in fits if not tilesense.climbs(land.set, look[0])]
                if not any(tile == (x, y) for _, tile, _ in draft.ledges):  # the other sides may be either: at worst, cliffs
                    looks[x, y] = (cliffs or fits)[0]
                    continue
                good = [look for look in fits if look not in cliffs]
            looks[x, y] = good[0]
            if len(good) < len(fits):
                passages[x, y] = {number for number, _ in good}
    return trial.as_tiles(looks), passages


def doors(draft):
    """Which door hangs in the doorways of each tile of a plan: {tile: its blueprint}"""
    if re.search(r"\b(no|without) doors\b", draft.wish.words):
        return {}
    (x1, y1, x2, y2), usual = draft.box, roomsense.DOORS.get(draft.land.set.file.lower(), "nw_door_normal")
    out = {(x, y): usual for x in range(x1, x2) for y in range(y1, y2)}
    for room in draft.rooms:
        if other := next((door for words, door in OTHER_DOORS if re.search(rf"\b({words})\b", room.name, re.I)), None):
            out |= dict.fromkeys(room.tiles, other)
            if room.ports:  # the doorway may belong to the passage before it
                out |= {(x + SIDES[side][0], y + SIDES[side][1]): other for (x, y), side in room.ports if (x + SIDES[side][0], y + SIDES[side][1]) in out}
    return out


def ordered(draft):
    """The rooms in the order in which one comes to them"""
    away = draft.steps()
    return sorted(range(len(draft.rooms)), key=lambda n: (away.get(n, 99), n))


def meant_in(draft, order):
    """-> what tells which rooms of this plan some words begin with, as jobs.room_meant does for an area that is there already: see roomsense.meant"""
    rooms = {number: draft.rooms[n] for number, n in enumerate(order, 1)}
    own = [number for number, room in rooms.items() if not (room.name.startswith("Way out") or room.extra and roomsense.WAY.search(room.name))] or [*rooms]
    every = roomsense.Rooms({number: (room.tiles, f"{room.name} {room.said}") for number, room in rooms.items()}, {number: roomsense.name_in(draft.name_said(n)) for number, n in enumerate(order, 1)})
    return lambda words, named=False: roomsense.meant(words, lambda: every, lambda by_way: own, interiors.recipe_of, "", named)


def numbers_of(place, meant):
    """The numbers of the rooms that a roomsense.Place names, [] if there is none like that"""
    return roomsense.numbers(roomsense.numbered(f"in {phrases.OPEN.sub('room', place.room)}", meant)[0][3:])


def asked_there(draft, order):
    """Furniture and people for rooms that only the finished plan can count, "a chest in the last chamber" -> ({number of a room: [(role, how many, where)]}, [the words for a room that isn't there], {number of
    a room: what it is for by these words}): a room with a king on his throne is his throne room"""
    out, lost, meant, hints = {}, [], meant_in(draft, order), {}
    for asks, place, text in draft.wish.later:
        if not (those := numbers_of(place, meant)):
            lost.append(text)
        hints |= {n: hints.get(n) or interiors.hinted(place.what, draft.wish.natural) for n in those}
        for role, many, where in asks:
            for n, share in (roomsense.shares(many, those) if len(those) > 1 else dict.fromkeys(those, many)).items():
                out.setdefault(n, []).append((role, share, where))
    return out, lost, hints


def title(draft, n):
    """What a room is called in the plan: "Chamber", if that is all that was said of it, and not "Stone", which is only the name of its floor"""
    room = draft.rooms[n]
    hit = roomsense.SAID.match(draft.name_said(n)) if not room.extra and room.name.lower() == str(draft.wish.called.get(room.ground)).lower() else None
    return roomsense.single(hit["noun"].lower()).capitalize() if hit and re.fullmatch(roomsense.ANY, hit["noun"], re.I) else room.name


def told(draft, order, lost=()):
    """The plan in words, with places to put things. lost: the words for a room that isn't there"""
    wish, near = draft.wish, draft.joined()
    number = {n: k for k, n in enumerate(order, 1)}
    out = [f"{len(wish.rooms)} room{'s' if len(wish.rooms) != 1 else ''}" + (f", plan {wish.number}" if wish.number > 1 else "") + f'. Another one: the same words with "plan {wish.number + 1}". In the order in which one comes to them, x and y in meters:']
    for n in order:
        room, to = draft.rooms[n], sorted(number[m] for m in near[n])
        if room.extra:
            tiles = sorted(room.tiles)
            x, y = (round(sum(v) / len(tiles) * 10 + 5) for v in zip(*tiles))
            size = f"{len(tiles)} tile{'s' if len(tiles) > 1 else ''}"
        else:
            xs, ys = [a for a, _ in room.spots], [b for _, b in room.spots]
            x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            if not {(a, b) for a in (math.floor(x), math.ceil(x)) for b in (math.floor(y), math.ceil(y))} <= set(room.spots):  # it has a bend
                x, y = min(room.spots, key=lambda s: (sum(abs(s[0] - a) + abs(s[1] - b) for a, b in room.spots), s))
            x, y = f"{x * 10:g}", f"{y * 10:g}"
            size = f"about {min(draft.land.width, max(xs) - min(xs) + 2)} x {min(draft.land.height, max(ys) - min(ys) + 2)} tiles"
        way = "" if n not in draft.entered else " (leads on)" if room.extra and n != draft.entered[0] and re.search(r"\b(down|up)\b", room.name, re.I) else " (way in)"
        side = roomsense.ON_A_SIDE.search(draft.name_said(n)) if wish.set.interior and not room.extra else None  # "Floor" twice, and nobody saw which chamber was the left one
        out.append(f"{number[n]}{way}: {title(draft, n)}{f' (said to be on the {side['side']})' if side else ''}, {size}, middle at x {x}, y {y}, to {', '.join(map(str, to)) or 'nowhere'}")
    if wish.gap:
        out.append(f"{wish.called[wish.gap[0]].capitalize()}: {len(draft.lake)} corners" + (f" instead of {wish.gap[2]}, which this tileset doesn't have" if wish.gap[2] else "")
                   + (", with a bridge" if draft.bridged else ", but no place for a bridge" if wish.bridge else ""))
    elif wish.over:
        out.append("Joined by bridges" if not draft.links else "Joined by strips of ground: this tileset has no fitting bridges")
    if draft.cut:
        out += gorges.told(draft, order)
    for top, (x, y), side in draft.ledges:
        middle = [round(sum(v) / len(top) * 10) for v in zip(*top)]
        out.append(f"A ledge {draft.land.set.step:g} m up around x {middle[0]}, y {middle[1]}. The slope to walk up is tile ({x}, {y}), from the {SIDE_NAMES[side]}")
    over = {tile for kind, way in draft.lanes if kind == "stream" for tile in way}
    for kind, way in draft.lanes:
        spots = [f"x {x * 10 + 5}, y {y * 10 + 5}" for x, y in (way[0], way[len(way) // 2], way[-1])]
        wet = [f"x {x * 10 + 5}, y {y * 10 + 5}" for x, y in way if kind == "road" and ((x, y) in over or all(name in wish.gaps.values() for name, _ in draft.land.corners_of(x, y)))]
        out.append(f"A {kind} from {spots[0]} over {spots[1]} to {spots[2]}" + (f", with a bridge at {wet[0]}" if wet else ""))
    for n in order:
        if (room := draft.rooms[n]).wished is not None and (size := wish.rooms[room.wished].get("measured")):
            out += measures.told(size, room.spots, title(draft, n), number[n])
    out += wish.unmet
    if draft.left:
        out.append(f"No room for: {', '.join(draft.left)}")
    if wrong := [f"{name} isn't {place.room}" for name, place, right in draft.right() if not right]:
        out.append(f"NOT where it was asked for: {'; '.join(wrong)}. \"plan {wish.number + 1}\" may have it")
    if people := [roomsense.numbered(one, meant_in(draft, order))[0] for one in wish.people if one not in lost]:
        out.append(f"Nobody is in it yet: {'; '.join(people)}. People come with make_person, creatures with place")
    if lost:
        out.append(f"NOT DONE, for there is no such room: {'; '.join(lost)}. There are {len(numbers_of(roomsense.place_in('in each room'), meant_in(draft, order)))} rooms, counted from the way in")
    if draft.cut and wish.crossing.broken:
        out.append(f"Not understood: {'; '.join([*gorges.stumps(draft), *wish.unknown])}")
    elif wish.unknown:
        there = {room["said"]: [number[n] for n, one in enumerate(draft.rooms) if one.wished is not None and wish.rooms[one.wished]["said"] == room["said"]] for room in wish.rooms} if wish.set.interior else {}
        whose = lambda one: f" in {its}" if (its := wish.lost.get(one)) == "the passage" and wish.set.interior else f" in room {there[its][0]}" if len(there.get(its, ())) == 1 and len(wish.rooms) > 1 else ""
        out.append(f"Not understood: {'; '.join(f'{one}{whose(one)}' for one in wish.unknown)}")
    return out
