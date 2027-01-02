"""The places of a wish: one hall, a pass with an inn and a cave, a mine with two levels, a hideout with three ways out. For demands.PLACED: each demand gets the name of the place where it belongs, and each
place the one call that makes it whole, with its rooms, its light and its sounds, and with what it lies behind."""
import collections
import json
import math
import re
from typing import NamedTuple

import colortext
import creatures
import demands
import emptied
import flooding
import furniture
import insides
import interiors
import leftright
import measures
import moods
import naming
import plans
import rooms
import roomsense
import ships
import signs
import terrain
import whereto
from demands import Demand
from shelf import bench

NOUNS = rf"(?:{insides.PUBLIC}|{insides.WORKS}|{insides.SKY.pattern[2:-2]}|{insides.ROOF.pattern[2:-2]}|{rooms.KINDS.pattern[2:-2]}|(?:{'|'.join(words for words, _ in insides.ELSE)})|schools?|academ(?:y|ies)|universit(?:y|ies)|monaster(?:y|ies)|abbeys?|pass|squares?|gates?|arenas?|shores?|coasts?|hideouts?|hide-outs?|mills?|lairs?|dens?|dungeons?|lighthouses?|outposts?|{insides.FORT}|{insides.OTHER_WORDS})"
WRITTEN = re.compile(r"\b(?:letter|note|book|scroll|diary|sign|map|contract|ledger)s?\s[^.;!?\n]*\b(?:that|which|how|about|from)\b[^.;!?\n]*$", re.I)  # what a letter tells of is not here
RAILS = re.compile(r"(?:(?:cart|railway|mine|iron)\s+)?(?:tracks?|rails)", re.I)
TRACKS = re.compile(r"\b(?:wol(?:f|ves)|bear|animal|foot|goblin|orc|deer|troll)\s*(?:tracks|prints)$", re.I)  # of whoever went there: no rails
NOUN = re.compile(rf"(?<![\w'’-])(?!(?:(?<=\bto )|(?<=\bcan )|(?<=\bmay )|(?<=\bcould ))store\b){NOUNS}(?![\w'’-]|\s+(?:days?|stalls?|booths?)\b|{demands.NAMES_A_THING.pattern})", re.I)  # on market day one is on a square, and who can store gold needs no shop
OF = re.compile(rf"\s+of\s+(?:(?:the|an?)\s+)?(?:(?:ancient|old|young|great|mighty|evil|dark|dead|lost|mad|wild|giant|{demands.SHADES}|(?:drowned|sunken|fallen|forgotten|burned|burnt|broken|hidden|sleeping|weeping|hanged|blind|silent|bleeding|nameless|faceless)(?!\s+(?:stands?|lies?|is|are|has|with|in|on|at|by|near|and|where|who|under|below)\b))\s+)*[\w'’-]+", re.I)  # "the lair of an ancient red dragon"
OF_A_PLACE = re.compile(rf"\s+of\s+(?:(?:the|an?)\s+)?(?:(?!(?:and|with|who|which|that|where|in|on|at|by|near)\b)[\w'’-]+\s+){{0,2}}?{NOUNS}(?:\s+(?:cit(?:y|ies)|towns?|villages?|castles?|harbou?rs?|fort(?:ress)?|camps?))?(?![\w'’-])", re.I)  # "the town hall of a small town", "the gate of a desert city"
AROUND = re.compile(r"\s*(?:(?:deep|high|far)\s+)?(?:on top of|at the (?:edge|foot|end|shore|heart|middle|outskirts|border) of|in|on|at|by|near|under|beside|outside|of|above|below)\s+", re.I)  # how a house lies in its land: "a post office in a busy city"
LIES = re.compile(r"\s+(?:(?:that|which)\s+(?:stands?|lies|is)\s+)?(?:(?:deep|high|far)\s+)?(?:on top of|in|on|at|by|near|under|beside|inside|within|above|at the (?:edge|foot) of)\s+(?=an?\s)", re.I)  # "a lodge deep in a snowy forest"
OUT_IN = re.compile(rf"(?:,?\s+(?:about\s+)?[\d.,]+\s*(?:m|meters?|metres?)\s+(?:high|tall))?(?:\s+(?:stands?|lies?|rises?|is|are)(?=\s))?(?:{LIES.pattern})", re.I)  # "a house 8 m high stands in a village"
OUTDOORS = re.compile(r"\b(?:houses?|cottages?|huts?|cabins?|farmhouses?|lodges?|inns?|taverns?|temples?|churches|church|chapels?|shrines?|barns?|stables?|(?:watch)?towers?|(?:wind|water)?mills?|smithy|smithies|barracks|mausoleums?)$", re.I)
ROCK = re.compile(r"an?\s+(?:[\w-]+\s+){0,2}(?:mountain|volcano|hill|cliff|rock|iceberg|glacier|tree)\b", re.I)  # what lies inside of it has no open sky around it
ON_A_HILL = re.compile(r"(?:\s+(?:that|which))?(?:\s+(?:stands?|lies|sits?|is|rises))?\s+(?:(?:high\s+)?(?:up)?on(?:\s+(?P<top>top)\s+of)?|atop|at\s+the\s+(?P<foot>foot|bottom|base)\s+of)\s+(?P<hill>an?\s+(?:[\w-]+\s+){0,2}?hill)\b(?!\s+(?:giants?|dwar(?:f|ves)|fort)\b)", re.I)
A_CASTLE = re.compile(r"\bcastle$", re.I)
CASTLE_ON_TOP = re.compile(r"\b(?:castle|fortress) on a hill, ", re.I)
SMALL_LAND = re.compile(r"\b(?:graveyard|cemetery|churchyard|farm|village|hamlet)$", re.I)  # it lies on the hill or below it, and is not all of the land
WAITS_OUT = re.compile(rf"(?<!you )\b(?:{demands.STANDS}|is|are)\s+(?P<out>outside)\b(?!\s+(?:of|the|his|her|their|its|an?|and)\b)", re.I)  # "his brother waits outside in a rowboat"
OUT = re.compile(r"(?:^|(?<=[.;!?\n]))\s*(?P<out>outside)\b(?!\s+of\b)", re.I)
OUT_THERE = re.compile(r"\s*,?\s+(?:in|on|at)\s+(?:the|its)\s+(?=[\w'’-]+)", re.I)  # "Outside, in the market square, a crier calls": where that is
IN_FRONT = re.compile(r"(?:^|(?<=[.;!?\n]))\s*(?:in front of|before|around|outside)\s+(?:(?:the|his|her|their|its)\s+[\w'’-]+|it)\s+(?:there\s+)?(?:lies|is|stretches|opens)\s+(?=(?:the|an?)\s)", re.I)  # "In front of the courthouse lies the market square"
OF_HOUSE = re.compile(r"(?:back ?|court)?yard|gardens?|park|orchard", re.I)  # these have the name of the house
GARDEN = re.compile(r"(?:(?:^|(?<=[.;!?\n]))\s*|,\s+(?:and|but|while)\s+(?=in\s))(?:(?:in|behind)\s+)?(?:the|its)\s+(?P<out>(?:gardens?|(?:court|back)?yard|orchard|graveyard|churchyard|park))\b(?=\s+(?:behind|of|has|have|is|are|lies?|there|stands?|sits?|holds|with|an?|two|three|four|five|six|some)\b|\s*[:,])", re.I)  # "The garden has a fountain": no room of the house
IN_ITS_ROOM = re.compile(rf"(?:(?:^|(?<=[.;!?\n]))\s*|(?:,(?:\s+(?:and|but|while))?|\band)\s+)(?P<at>in\s+(?:the|its)\s+(?:[\w'’-]+\s+)??(?P<room>{roomsense.NAMED}|halls?|crypts?|vaults?|cells?))(?![\w'’-])", re.I)  # "In the yard four guards train, and in the kitchen a cook works": there is no kitchen in the yard
IN_ITS_YARD = re.compile(rf"\bin\s+(?:the|its)\s+(?={OF_HOUSE.pattern})", re.I)
WITH_A_YARD = re.compile(r"(?:\s+(?:that|which)\s+has|\s+has|\s+with)\s+(?P<at>(?:an?|its\s+own)\s+(?:(?:small|large|big|wide|old|quiet|walled|inner|green|lovely|wild|stone|paved|little)\s+)*(?P<out>(?:back ?|court ?)?yard|garden|orchard))\b(?!\s+(?:gnomes?|gate|wall|door)\b)", re.I)  # "a castle with a courtyard. A well stands in the courtyard"
OVER = re.compile(r"\s+(?:over|across)\s+an?\s+(?:[\w-]+\s+){0,2}?(?:gorges?|canyons?|ravines?|chasms?|abyss|rivers?|streams?|brooks?|lakes?|moats?|swamps?|valleys?)\b", re.I)  # "a stone bridge over a deep gorge"
DRAWN = re.compile(r"\b(?:coasts?|shores?|beach(?:es)?|cliffs?|bridges?|gorges?|canyons?|harbou?rs?|docks?|quays?|piers?|waterfalls?|(?:market |town |village )?squares?|market ?places?|plazas?)\b(?!\s+(?:villages?|towns?|city|cities|taverns?|inns?))", re.I)  # these have to be on the map, too, and are not only its name
HOLDS = re.compile(r"(?:\s+(?:serves?|is used)\s+as\s+(?:an?\s+)?[\w-]+)?\s*:", re.I)  # "A temple serves as a hospital: ten beds, .." tells what is inside
THERE = re.compile(r"\s*(?:there|in it|in there)\s+(?:sits?|stands?|lies?|waits?|sleeps?|lives?|hangs?|works?)\b", re.I)  # "a trapdoor leads to a cellar with ropes. There sits a pale woman"
PART_OF = re.compile(r"(?P<part>gates?|walls?|yards?|(?:court|church)yards?|gardens?|parks?|roofs?|grounds|edge|foot|middle|cent(?:er|re))\s+of\s+(?:the|an?)\s+(?P<whole>[\w'’ -]+)", re.I)  # "the gate of a castle"
INTO = re.compile(r"(?:^|(?<=[.;!?\n]))\s*(?:(?P<how>inside|in|within|at|on)\s+(?:the|its|this|that|an?)\s+(?P<what>[\w'’ -]+?)(?=\s*[,:]|\s+(?:(?:by|at|on|near|beside|behind|below|under|before|next to)\s+)?(?:the|an?|there|two|three|four|five|six|some|is|are|sits?|stands?|lies?|lives?|burns?|\w+ed)\b)|(?P<out>outside)\b(?!\s+(?:of|the)\b))", re.I)
LEVEL = re.compile(r"\b(?P<up>above|upstairs|on the (?:first|upper) (?:level|floor))\s*[:,]|\b(?P<down>below|downstairs|deeper down|on the (?:second|lower) (?:level|floor))\s*[:,]", re.I)
BOTH = re.compile(r"(?:^|(?<=[,;:.!?\n]))\s*(?:and\s+)?(?:(?P<up>above|upstairs)|(?P<down>below|downstairs|underneath))\s*(?:[,:]|(?=\s(?:(?:is|are|lies?)\s+)?(?:the|an?|two|three|four|five|six)\s))", re.I)  # "above a camp with three tents, below a temple"
ENTERED = re.compile(r"(?:(?!\bwhere\b)[^.;:!?\n])*?\b(?:(?:one|you|we|they|(?:the )?players?|people|somebody|anybody)\s+(?:can|may|could|shall|should)\s+(?:also\s+)?(?:enter|visit|(?:go|walk|get|step|look)\s+in(?:to|side)?)|(?:can|may) be entered)\b", re.I)  # a house that is a place of its own
LABEL = re.compile(rf"(?:^|(?<=[.;!?\n]))\s*(?:(?:the|in the|an?)\s+)?(?P<what>(?:[\w'’-]+\s+)?{NOUNS})\s*:", re.I)  # "Square: a well. Chapel: an altar"
LEVELS = re.compile(rf"\b(?P<many>{demands.NUMBER.pattern})\s+(?:levels|floors|storeys|stories)\b", re.I)
FLOOR = re.compile(r"(?:\b(?P<at>on|in|at)\s+)?\bthe\s+(?P<which>ground|first|second|third|fourth|fifth|top|upper|uppermost|highest|last|middle|bottom|lower|lowest)\s+(?:floor|storey|story|level)\b(?!\s*of\s+(?:the|an?)\s+(?:cave|mine|dungeon|crypt)s?\b)", re.I)  # "The second floor is a laboratory"
LAND_BY = re.compile(rf"(?:^|(?<=[.;!?\n]))\s*(?P<what>(?:the|an?)\s+(?:[\w'’-]+\s+){{0,2}}?{NOUNS})\s+(?:behind|around|below|before|beyond|outside|in front of|beside|near|next to|at the foot of)\s+(?:it|(?:the|this)\s+(?P<by>[\w'’-]+))(?=\s+[a-z]|\s*:)", re.I)  # "The marsh behind the tower has a boardwalk"
WAYS = re.compile(r"\b(?:ways?|exits?|entrances?)\s*(?:out|in)?\s*:\s*(?P<list>[^.;!?\n]+)", re.I)
GOES = re.compile(r"^\s*(?:and\s+)?(?:(?:one|another|the (?:first|second|third|last)(?: one)?)\s+)?(?:(?:goes|leads|leading|going)\s+)?(?:(?P<way>up|down|out)\s+)?(?:to|into|onto|through)\s+(?P<goal>(?:the|an?)\s+[\w'’ -]+)", re.I)
FURTHER = re.compile(r"""(?:\b(?:leads?|leading|opens)\s+(?:from\s+(?:there|here|it)\s+)?(?:(?P<how>up|down|out)\s+)?(?:to|into|onto)|\b(?:one|you|(?:the|a)\s+players?|somebody|anybody)\s+(?:goes|go|comes?|enters?|climbs?)(?:\s+(?P<by>up|down|out))?(?:\s+(?:to|into))?
    |\bthere\s+(?:one|you|they)\s+(?:finds?|reach(?:es)?|sees?)|\b(?:(?P<under>(?:below|beneath|underneath)(?:\s+(?:it|(?:the|its)\s+[\w-]+))?|downstairs)|under\s+(?:it|(?:the|its)\s+[\w-]+)|(?P<over>above|upstairs))\s+(?:is|are|lies?|there\s+(?:is|are)))\s+(?=(?:the|an?|his|her|their|its|two|three|four|five|six|seven|eight)\s)""", re.I | re.X)  # a place behind, below or above the first one, told in a sentence of its own
STAIRS = re.compile(r"\b(?:stairs?|staircase|steps|ladder|trap\s?doors?|hatch|tunnel|shaft|passage)\b", re.I)
STOREY = re.compile(rf"(?:^|(?<=[.;,!?\n]))\s*(?:and\s+)?(?P<what>(?:the|an?)\s+(?:[\w-]+\s+){{0,2}}?{NOUNS})\s+(?:(?P<below>below|beneath|underneath|downstairs)|above|upstairs)\b", re.I)  # "The cold cellar below holds the oldest barrel"
ON_LEGS = re.compile(r"\b(?:watch|look-?out|guard)[ -]?towers?$", re.I)  # beside a camp it is one of wood, and no guardroom with a cage under the open sky
A_CAMP = re.compile(r"\b(?:camp|campsite|encampment)$", re.I)  # it has no house, and what stands in it tells where it is
WITH_ALL = re.compile(r"\s+(?:with|of)\s+(?:(?!\b(?:on|atop|at)\b)[^.;:!?\n])+?(?=\s+(?:(?:up)?on|atop|at)\s)", re.I)  # "a camp with three tents at the foot of a hill"
BENEATH = re.compile(r"(?:\s+(?:that|which))?(?:\s+(?:lies|is|lie|are))?(?:\s+(?:deep|hidden|far|right|just|directly))?\s+(?:under|below|beneath|underneath)\s+(?=an?\s)", re.I)  # "a crypt under a church"
HAS_BELOW = re.compile(rf"\bwith\s+(?P<what>an?\s+(?:[\w-]+\s+){{0,2}}?{NOUNS})\s+(?:under|below|beneath|underneath)(?:\s+(?:it|the\s+[\w'’-]+))?(?=\s*(?:[.,;:!?\n]|$|and\b))", re.I)  # "a church with a crypt below"
STANDS_ABOVE = re.compile(r"(?:houses?|cottages?|huts?|cabins?|farmhouses?|farms?|lodges?|inns?|taverns?|temples?|church|cathedrals?|chapels?|shrines?|barns?|stables?|(?:watch|bell)?towers?|lighthouses?|(?:wind|water)?mills?|smithy|barracks|"
                          r"castles?|keeps?|forts?|fortress|palaces?|manors?|mansions?|villas?|monastery|abbeys?|schools?|town ?halls?|guild ?halls?|hills?|graveyards?|cemetery|churchyards?|ruins?|villages?)", re.I)
BELOW_IT = re.compile("under|below|beneath|underneath", re.I)
DEEP = re.compile(r"\b(?:cellars?|prisons?|jails?|gaols?|torture chambers?|caves?|caverns?|crypts?|tombs?|catacombs?|dungeons?|sewers?|drains?|mines?|attics?|lofts?|hide-?outs?|(?:thieves|assassins|smugglers)['’]?\s+(?:guilds?|dens?|lairs?))\b", re.I)
WITHIN = re.compile(r"(?:^|(?<=[.;!?\n]))\s*inside\s+(?:is|are|there|one|you|an?|two|three|four|five|six|some|somebody)\b", re.I)
SECRET = re.compile(r"\b(?:secret|hidden|concealed)\b", re.I)
FLOWS = re.compile(r"\s+where\s+(?P<what>(?:rivers?|streams?|lakes?|pools?|seas?)\s+of\s+(?:lava|magma|fire|acid|blood)|lava|magma)\s+(?:flows?|runs?|boils?|glows?|bubbles?)\b", re.I)  # "a hall where rivers of lava flow"
WITH = re.compile(r"(?:\s+(?:upstairs|downstairs|next door|nearby))?\s+with\s+(?:(?!\b(?:and|who|which|that|where|leads?|goes|climbs?)\b)[^,.;:!?\n])+", re.I)
BESIDE = re.compile(r"\s+(?:beside|next to|near|behind)\s+(?:it|(?:the|a)\s+[\w-]+)", re.I)
KNOWN = re.compile(r"\b(?:at|on|in|to|from|by|near|before|beside|behind|around|inside|through|into|of|towards?)\s+(?:the|his|her|their|its|this|that)\s+(?:[\w-]+\s+)?$", re.I)
MADE = re.compile(r"^\W*(?:please\s+)?(?:(?:can|could|would) you\s+)?(?:please\s+)?(?:make|build|create|design|i(?:'d like| want| need))\s+(?:me\s+|us\s+)?(?P<what>(?:an?|the)\s+(?:(?!\b(?:and|who|that|which|where)\b)[\w'’-]+\s*?){1,6}?)"
                  r"(?=\s*:|\s+(?:with|after|before|for|full of|where|in|on|at|near|under|during|by)\b(?=[^.;!?\n]*:))", re.I)  # "make a hospital after a battle: ten beds": whatever stands before the list is the place
FETCHED = re.compile(r"\b(?:carr(?:y|ies|ying)|bring(?:s|ing)?|drink(?:s|ing)?|fetch(?:es|ing)?|pours?|beg(?:s|ging)? for|asks? for|buckets? of|full of|hear(?:s|ing)?)\s+(?:(?:the|some|fresh|cold|hot)\s+)*$", re.I)  # two nurses who carry water need no lake
CHAMBERS = re.compile(rf"\b(?P<many>{demands.NUMBER.pattern})\s+(?:[\w-]+\s+)?(?:chambers|rooms|halls|caves|caverns|cells)(?:\s+in\s+a\s+(?:row|line|circle|ring))?\b", re.I)
BEGINS = re.compile(rf"^\W*(?:please\s+)?(?P<what>(?:an?|the)\s+(?:(?!\b(?:and|who|that|which|where|with|in|on|at|by|of|for)\b|{whereto.BY})[\w'’-]+\s*?){{1,4}}?)(?=\s*:|\s+(?:with|where|in|on|at|by|near|under|during|full of)\b|\s+{whereto.BY})", re.I)  # whatever a wish begins with is its place, if it names no other one
ALL_ALONE = re.compile(r"^\W*(?P<what>(?:an?|the)\s+(?:(?!\b(?:and|who|that|which|where|with|in|on|at|by|of|for)\b)[\w'’-]+\s*?){1,3}?)\s*[.!\n](?=\s*\S)(?P<there>(?=[^.!?\n]*\b(?:there|here|inside|in it)\b))?", re.I)  # a whole sentence of its own
NEARBY = re.compile(rf"(?:\s+(?:by|near|beside)\s+(?:the|an?)\s+(?:[\w'’-]+\s+){{0,2}}?{NOUNS}(?![\w'’-]))?", re.I)  # "a frobnicary by the pond" is no pond
DOING = re.compile(rf"^(?:an?|the)\s.*\s(?!\w*(?:works|barracks|gallows|ss|us|is)\b)\w+s(?:\s+(?:here|there|alone|together|now|still|always|again|upstairs|outside|inside))?$|\s{demands.STANDS}$", re.I)  # "a king sits at the table", "an old miller lives here with": it begins with somebody who does something
HOUSES = re.compile(r"\b(?:house|hut|cottage|cabin|inn|tavern|barn|temple|church|cave|cavern|crypt|mausoleum|farmhouse|stable)s?$", re.I)  # what a land has with a doorway
OWN_NAME = re.compile(r"^\s*(?!(?:Please|Hello|Hi|Hey|Now|Next|First|Then|Well|Okay|OK|Yes|No|Thanks|So|Also|Aurora|Claude)\b)(?P<name>[A-Z][\w'’-]*(?:\s+(?:(?:of|the|and)\s+)*[A-Z][\w'’-]*){0,3})\s*,\s*$")  # "Port Elm, a harbor village"
GREEN = re.compile(r"(?i:\b(?:on|at|in)\s+)(?P<what>(?i:the\s+(?:village|town|city)\s+(?:green|square|common|meadow|market ?place)))(?i:\s+(?:of|in)\s+)(?P<name>[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*){0,2})")  # "a harvest festival on the village green of Applewick"
BY_NAME = re.compile(r"(?i:(?:the|an?)\s+(?:[\w-]+\s+)?(?:village|town|city|hamlet|settlement|port|castle|fort))(?P<name>\s+[A-Z][\w'’-]*(?:\s+(?:(?:of|the)\s+)?[A-Z][\w'’-]*){0,3})$")  # "in the village Lower Marsh"
TOWN_OF = re.compile(r"(?i:the\s+(?:[\w-]+\s+)?(?:village|town|city|hamlet|settlement|port)\s+of)(?P<name>\s+[A-Z][\w'’-]*(?:\s+(?:(?:of|the)\s+)?[A-Z][\w'’-]*){0,3})$")  # "the small town of Hollenfels"
IN_TOWN = re.compile(r"(?i:\s+(?:in|at|of)\s+the\s+(?:[\w-]+\s+)?(?:village|town|city|hamlet|settlement|port)(?:\s+of)?)(?P<name>\s+[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*){0,2})")  # "a winter market in the small town of Hollenfels"
EVENT = re.compile(r"^\W*(?P<what>(?:(?:an?|the)\s+)?(?:(?!(?:and|with|on|in|at|who|that|which)\b)[\w'’-]+\s+){0,3}?(?:festivals?|festivit(?:y|ies)|fairs?|carnivals?|feasts?|celebrations?|weddings?|funerals?|markets?|bazaars?))\s+(?:on|in|at)\s+(?:the|an?)\s+"
                   r"(?P<there>(?:(?:village|town|city|market|castle|small|big|snowy|muddy|old)\s+){0,2}(?:green|square|common|meadow|market ?place|field|graveyard|cemetery|churchyard|beach|orchard|garden))\b(?!\s+(?:of|in)\s+[A-Z])", re.I)  # "Winter festival on the village green": the name is that of the feast, and the land is the green
A_FAIR = re.compile(r"\b(?:fairs?|festivals?|festivit(?:y|ies)|carnivals?|markets?|bazaars?)$", re.I)
ALL_FAIR = re.compile(r"^\W*(?P<what>(?:an?|the)\s+(?:(?:[a-z'’-]+)\s+){0,2}?(?:fairs?|festivals?|carnivals?))(?=\s*(?:[.,;:!\n]|$)|\s+with\b)", re.I)  # "A village fair. A juggler performs": it is on the green
SHOWN_THERE = re.compile(r"\b(?:juggl|perform|musician|bards?\b|minstrel|sing|danc|acrobat|puppet|actors?\b|theat|plays? the\b|fire ?eat)", re.I)  # who wants a stage
LANDS = rf"\s+(?:in|on|at|by|near|beside)\s+(?:the\s+(?:edge|foot|end|shore|heart|middle|outskirts|border|side)\s+of\s+)?(?:the|an?)\s+(?:[\w'’-]+\s+){{0,2}}?{insides.SKY.pattern}"
ON_THE_WAY = r"(?:(?<=\bcaravan)|(?<=\bcircus)|(?<=\bconvoy)|(?<=\bexpedition))"  # they are a place while they rest: "a dragon rests in the desert" is one who does it
RESTS = re.compile(rf"(?:{ON_THE_WAY}\s+(?:(?:is|has)\s+)?(?:resting|camped|stopped|halted|rests|camps|halts|stops)(?=\s))?", re.I)
MADE_THERE = re.compile(rf"^\W*(?:please\s+)?(?:(?:(?:can|could|would) you\s+)?(?:please\s+)?(?:make|build|create|design|i(?:'d like| want| need))\s+(?:me\s+|us\s+)?)?(?P<what>(?:an?|the)\s+(?:(?!\b(?:and|who|that|which|where|with|in|on|at|by|of|for)\b)[\w'’-]+\s*?){{1,4}}?)(?={LANDS}\s*[.!\n]|{ON_THE_WAY}\s+(?:(?:is|has)\s+)?(?:resting|camped|stopped|halted|rests|camps|halts|stops){LANDS}\s*[.!\n])", re.I)  # "I want a caravan stop at the edge of the desert.", "A caravan rests in the desert."
AN_ITEM = re.compile(r"\b(?:swords?|axes?|bows?|\w*hammers?|daggers?|maces?|spears?|staffs?|shields?|helmets?|helms?|crowns?|rings?|amulets?|necklaces?|cloaks?|boots|gloves|belts?|armou?r|robes?|wands?|rods?|books?|scrolls?|potions?|gems?|keys?|items?|weapons?|spells?|scripts?|traps?|fights?|quests?|boss|monsters?|creatures?)$", re.I)  # "I need a sword in the desert" is no place
RUINS = re.compile(r"(?:^|(?<=[.;!?\n]))\s*(?:(?P<how>in|inside|below|under)\s+)?(?P<what>(?:the|these|those|its)\s+(?:[\w-]+\s+)?ruins?)\s*,?\s+(?:(?:has|have|holds?|contains?)\s+|(?:there\s+)?(?:is|are)\s+)(?=(?:an?|one|two|three|four|five|six|several|some)\s+(?:[\w-]+\s+){0,3}(?:rooms?|chambers?|halls?|cells?|vaults?|tombs?)\b)", re.I)  # "The ruins have two half buried rooms": one goes down into them
BESIDE_IT_IS = re.compile(r"(?:^|(?<=[.;,!?\n]))\s*(?:and\s+)?(?:(?:on|to)\s+(?:the|its|your)\s+(?:left|right|other side)(?:\s+(?:hand|side))?|behind\s+(?:it|that|the \w+)|next to (?:it|that)|beyond(?: it| that)?|at the (?:back|far end))\s*,?\s+(?:there\s+)?(?:is|lies|opens)\s+"
                          r"(?P<what>an?\s+(?:(?!(?:with|and|of|for|where)\b)[\w'’-]+\s+){0,2}?(?:chamber|room|hall|passage|corridor|cell|alcove|niche|cave|cavern|vault))\b", re.I)  # "On the left is a chamber with nets": a room of the same house
HELD_THERE = re.compile(r"\b(?:markets?|bazaars?|fairs?|festivals?|feasts?|squares?|greens?|harbou?rs?|docks?|streets?)$", re.I)  # and no inn: that has a name of its own, whatever the town is called
BY_WATER = re.compile(r"\b(?:by|at|beside|near|along|on)\s+the\s+(?P<what>river|stream|brook|lake|pond|sea)\s+(?:in|at|of)\s+$", re.I)  # "a spring fair by the river in the village Lower Marsh"
CALLED = re.compile(r"""\s*,?\s*(?:called|named)\s+["'“]?(?P<name>(?:[Tt]he\s+)?[A-Z][\w'’-]*(?:\s+(?:(?:of|and|the)\s+)*[A-Z][\w'’-]*)*)["'”]?""")  # "a tavern called The Salt Lantern"
INDOORS = re.compile(r"\b(?:(?:the|a|its)\s+(?:bar|counter|hearth|fireplace)|at\s+(?:a|the|one)\s+table)\b", re.I)  # nobody stands behind a bar in the middle of a village
UNDER = re.compile(r"\b(?:tunnels?|passage|sewers?|mines?|dungeons?|tombs?|catacombs?|lairs?|dens?|hideouts?|pits?|caverns?|vaults?|cellars?)\b", re.I)
LIVES_IN = re.compile(r"\b(?:lair|den|nest|cave|hideout|home|house|hut|cabin|tower)\s+of\s+$", re.I)  # "the lair of an ancient red dragon": he is asked for, too
BELOW = re.compile(r"(?:\s+of\s+(?:(?:an?|the)\s+)?(?:[\w'’-]+\s+){1,3}?)?\s*\b(?:in|inside|within|below|beneath|under)\s+(?:(?:the|an?|some)\s+)?(?:(?:old|ancient|dark|flooded|abandoned|forgotten|former)\s+){0,2}"
                   r"(?P<what>sewers?|catacombs?|crypts?|caves?|caverns?|mines?|dungeons?|ice ?caves?|mountains?|hills?|cliffs?|(?:(?<=under the )|(?<=below the )|(?<=beneath the ))(?:city|town|village|streets?))\b(?!\s+(?:of|under|below|beneath)\s+(?:his|her|their|its)\b)", re.I)  # what a hideout or a guild is made of: "the hideout of a thieves' guild in the sewers"
OF_ANY_KIND = re.compile(r"\b(?:hideouts?|hide-outs?|bases?|headquarters|camps?|dens?|lairs?|guilds?|guild ?halls?|houses?|homes?|temples?|shrines?|markets?|quarters|refuges?|shelters?|laborator(?:y|ies)|prisons?|brewer(?:y|ies)|smith(?:y|ies)|forges?|workshops?|tombs?|librar(?:y|ies)|vaults?)$", re.I)
FROM = re.compile(r"(?:^|(?<=[.;,!?\n]))\s*(?:and\s+)?(?P<by>(?:an?|the|one)\s+[^,.;!?\n]{2,60}?)\s+(?:leads?|goes|comes?|climbs?)\s+(?:(?:down|up|in|inside|there|here|into it|to it)\s+){0,2}from\s+", re.I)  # "a manhole with a ladder leads down from an alley"
WEATHER = re.compile(r"\b(?:wind|winds|storms?|rain|thunder|waves?|sea|surf|gulls?|seagulls|birds?|owls?|crows?|ravens?|wol(?:f|ves)|crickets?|frogs?|river|stream|waterfall|night|dark|dawn|dusk|sun|sunny|moon|moonlight|snow|fog|foggy|mist|misty|cloud\w*|evening|morning|noon|day|autumn|winter|summer|spring)\b", re.I)  # what is around a house and not in it
ALL_AROUND = re.compile(rf"\s*(?:it\s+(?:is|rains|snows|storms)|the\s+(?:sun|moon|wind|weather|sky)|there\s+is\s+(?:an?\s+)?(?:[\w-]+\s+)?(?:wind|storm|fog|mist|rain))\b(?=[^.;!?\n]*{WEATHER.pattern}|\s)", re.I)
GRATE = re.compile(r"\b(?:manholes?|sewers?|gullies|gully|grates?)\b", re.I)
MAIN = ((r"schools?|school ?houses?|academ(?:y|ies)|universit(?:y|ies)|colleges?", r"class ?rooms?|school ?rooms?|lecture \w+"), (r"court ?houses?", r"court ?rooms?"), (r"hospitals?|clinics?|asylums?|infirmar(?:y|ies)", r"wards?|sick ?rooms?"),
        (r"monaster(?:y|ies)|abbeys?|convents?|cloisters?|priory", r"chapels?|church"), (r"theat(?:er|re)s?|playhouses?|operas?|opera ?houses?", r"stages?|auditoriums?"), (r"prisons?|jails?", r"cells?"))  # (a house, the room that makes it one)
MOST = 30  # letters of a name


class Feast(NamedTuple):
    what: str
    there: str
    start: int
    what_end: int
    end: int


class Site(NamedTuple):
    name: str
    start: int           # where the wish begins to speak of it
    end: int
    words: str           # what it is, in the user's words
    of: str = ""         # what it lies behind: "Snowy Pass > inn"
    outside: bool = False
    level: int = 0       # 1, 2 ... of several, the first one is where one comes in
    lone: tuple = ()     # (start, end) of the building in this land of which nothing more is told, see seen_from_outside
    own: bool = False    # it is another place than the first one, for it has a name of its own, see others_by_name
    road: str = ""       # the place from which a road leads here, if both lie under the open sky


def sentences(wish):
    """[(start, end)]"""
    marks = [0, *(hit.end() for hit in re.finditer(r"[.;!?\n]+", wish)), len(wish)]
    return [(a, b) for a, b in zip(marks, marks[1:]) if wish[a:b].strip(" .;!?\n")]


THROUGH = re.compile(r"(?:\s+(?:that|which))?(?:\s+(?:leads?|leading|winds?|winding|runs?|running|goes|going|cuts?|cutting|snakes?|twists?))?\s+(?:through|across)\s+(?:the|an?)\s+(?:(?!(?:and|with|who|which|that|where|in|on|at|by|near)\b)[\w'’-]+\s+){0,2}?"
                     r"(?:forests?|woods|woodlands?|jungles?|swamps?|marsh(?:es)?|bogs?|moors?|deserts?|dunes|tundra|mountains|hills|meadows?|fields|plains?|snow|canyon|gorge|valley)(?![\w'’-])", re.I)  # "a road leads through the forest to an old mill": that was a road, and no forest
_VILLAGE, _CASTLE, _HILL = r"(?:an?|the)\s+(?:(?!(?:and|with|of)\b)[\w'’-]+\s+){0,2}?(?:village|hamlet|town|settlement)", r"(?:an?|the)\s+(?:(?!(?:and|with|of)\b)[\w'’-]+\s+){0,2}?(?:castle|fortress)", r"(?:\s+(?:up)?on\s+(?:top\s+of\s+)?(?:an?|the)\s+(?:[\w-]+\s+)?(?:hill|rock|cliff))"
# a village with a castle over it is one land, and the castle has no village in its halls
CASTLE_OVER = (re.compile(rf"(?P<castle>{_CASTLE}){_HILL}?(?:\s+(?:that|which))?(?:\s+(?:looms?|towers?|rises?|stands?|sits?|lies|watches|looks|keeps\s+watch|is)(?:\s+(?:high|tall|dark|proudly|down|out))*{_HILL}?)?\s+(?:over|above|overlooks|overlooking|guards|dominates)\s+(?:the\s+(?:houses|roofs|huts|cottages)\s+of\s+)?(?P<village>{_VILLAGE})\b", re.I),
               re.compile(rf"(?P<village>{_VILLAGE})(?:\s+(?:that|which))?(?:\s+(?:lies|stands|nestles|huddles|sits|is))?(?:\s+(?:with|below|beneath|under|by|near|beside|at\s+the\s+foot\s+of|in\s+the\s+shadow\s+of))\s+(?P<castle>{_CASTLE})\b{_HILL}?(?:\s+(?:over|above|behind|beside|near)\s+(?:it|them|the\s+(?:village|houses|roofs)))?", re.I),
               re.compile(rf"(?P<castle>{_CASTLE}){_HILL}(?:\s+in\s+(?:the\s+)?(?:[a-z]+\s+)?(?:winter|snow|mountains))?(?:\s*,\s*(?:and\s+|with\s+)?|\s+(?:and|with)\s+)(?P<village>{_VILLAGE})(?:\s+(?:below|beneath|under)(?:\s+(?:it|the\s+(?:castle|hill)))?)?\b", re.I))  # "a castle on a hill, a village, a smithy" had them all in its halls
TOWER_OVER = re.compile(rf"(?P<tower>(?:an?|the)\s+(?:(?!(?:and|with|of)\b)[\w'’-]+\s+){{0,2}}?(?:\w*tower|light ?house|church|temple|cathedral|keep|windmill)){_HILL}?\s+(?:(?:looms?|towers?|rises?|stands?|watches)\s+(?:(?:high|tall|dark|proudly|out)\s+)*)(?:over|above)\s+"
                        rf"(?:the\s+(?:houses|roofs|huts|cottages)\s+of\s+)?(?P<village>{_VILLAGE})\b", re.I)  # it became an area called "Tower Towers"
A_WAY = re.compile(r"\b(?:roads?|paths?|trails?|tracks?|ways?)$", re.I)


def phrase(wish, hit):
    """(start, end) of all that belongs to the name of a place: "a small harbor town" and "a school of magic" """
    end = hit.end()
    while more := re.match(rf"\s+(?!(?:inside|indoors|outside)\s+(?:an?|the|of)\b)(?={NOUNS}\b)", wish[end:], re.I):  # a town square is no town. "a brewery inside a mountain" is only a brewery
        end = NOUN.match(wish, end + more.end()).end() if NOUN.match(wish, end + more.end()) else len(wish)
    if (of := OF_A_PLACE.match(wish, end) or OF.match(wish, end)) and re.search(r"(?:school|academy|temple|house|city|town|village|tower|hall|guild|tomb|lair|cave|crypt|land|valley|gates?|walls?|yard|garden|park|roof|grounds)s?$", wish[hit.start():end], re.I):
        end = of.end()
    if (through := THROUGH.match(wish, end)) and A_WAY.search(wish[hit.start():end]):
        end = through.end()
    return demands.whole(wish, hit.start()), end


def flowing(wish, end):
    """What flows in the hall that is named there -> (words for its call, where they end in the wish)"""
    flows = FLOWS.match(wish, end)
    if not flows:
        return "", end
    island = re.match(r"\s*,?\s*(?:and\s+)?with\s+an?\s+island\b(?:\s+in\s+the\s+middle)?", wish[flows.end():], re.I)
    return f" with {flows['what']}{' and an island in the middle' if island else ''}", flows.end() + (island.end() if island else 0)


def titled(words):
    """How a place is called: "the gate of a castle" -> "Castle Gate" """
    words = PART_OF.sub(lambda hit: f"{hit['whole']} {hit['part']}", measures.unsized(words))  # no hall is called "M Long Hall"
    words = re.sub(rf"^(?:{demands.FIRST}\s+)+", "", words.strip(), flags=re.I)
    words = re.sub(rf"^(?P<way>.*?(?:{A_WAY.pattern[:-1]}))(?P<through>{THROUGH.pattern})$", lambda hit: f"{re.split(r' (?:the|an?) ', hit['through'], maxsplit=1, flags=re.I)[1]} {hit['way'].split()[-1]}", words, flags=re.I).replace("mountains ", "mountain ").replace("hills ", "hill ")  # "a road leads through the forest" -> "Forest Road"
    while len(words) > MOST and (of := re.match(r"(.*?\bof\s+)(?:(?:the|an?)\s+)?(?!(?:the|an?)\s)\S+\s+(\S.*)", words)):  # "Lair of an Ancient Green Dragon" -> "Lair of the Green Dragon", never "of an Ancient .."
        words = f"{of[1]}the {re.sub(r'^(?:the|an?) ', '', of[2], flags=re.I)}"
    while len(words) > MOST and " " in words:
        words = words.partition(" ")[2]
    return " ".join(word if word in ("of", "the", "a", "an") else word[:1].upper() + word[1:] for word in words.split())


def is_open(name, words=""):
    """Whether such a place lies under the open sky"""
    found = insides.fitting(name, words, "")
    return bool(found) and not insides.roofed(found[0])


def in_the_land(wish, words, end):
    """The tileset of a fort of which the land around it is told, "a fort in the mountains", or "": that is no longer the inside of one"""
    return insides.fitting("Border Fort", "", "")[0] if re.search(rf"\b{insides.FORT}$", words, re.I) and re.match(insides.IN_THE_LAND, wish[end:], re.I) else ""


def hears(wish, so_far=()):
    """demands.HEARS: a place that is only known by where its name stands in the wish, and how many chambers it shall have"""
    out, taken = [], [(one.start, one.end) for one in so_far if one.kind]
    for hit in BESIDE_IT_IS.finditer(wish):
        if all(hit.end("what") <= a or hit.start("what") >= b or (a, b) == hit.span("what") for a, b in taken) and not (EVENT.match(wish) or is_open(main["what"] if (main := made(wish)) else "")):
            out.append(Demand(hit["what"], "room", start=hit.start("what")))
    if (hit := made(wish)) and not EVENT.match(wish) and not NOUN.search(hit["what"]) and not any(
            one.end == hit.end("what") if one.kind in ("person", "thing", "looks") else one.kind and one.start < hit.end("what") and one.end > hit.start("what") for one in so_far):  # "a smuggler ship's hold" is no smuggler, but "The entrance with a cart" is heard already
        out.append(Demand(hit["what"], "area", start=hit.start("what")))
    for hit in ON_A_HILL.finditer(wish):  # where a house or a village stands, see checks
        which = "foot" if hit["foot"] else "top"
        if hit[which] and (house := next((noun for noun in NOUN.finditer(wish, 0, hit.start()) if noun.end() == hit.start() or A_CAMP.search(noun[0]) and past_all(wish, noun.end()) == hit.start()), None)):
            its = wish[slice(*phrase(wish, house))]
            out += [Demand(hit[which], "looks", about=its, start=hit.start(which))] if any(kind.search(its) for kind in (OUTDOORS, A_CASTLE, SMALL_LAND, A_CAMP)) else []
    for hit in CHAMBERS.finditer(wish):
        if all(hit.end() <= a or hit.start() >= b or (a, b) == hit.span() for a, b in taken) and not KNOWN.search(wish[:hit.start()]):  # the same words are its own of the round before
            out.append(Demand(hit[0], "room", demands.number(hit["many"], "x"), start=hit.start()))
    return out


def aside(wish, so_far=()):
    """demands.HEARS, after all that hears a room: on which side of whoever comes in it lies"""
    taken = [(one.start, one.end) for one in so_far if one.kind and not (one.kind == "looks" and roomsense.ON_A_SIDE.fullmatch(one.words))]  # each round answers anew
    sides = {side[1:]: one for one in so_far if one.kind == "room" and one.many and not re.search(rf"\b{roomsense.PASSAGE}$", one.words, re.I) and (side := side_of(wish, one)) and all(side[2] <= a or side[1] >= b for a, b in taken)}
    if sides and (first := first_place(wish, so_far)) and is_open(wish[slice(*first)]):  # the tavern of a village lies on nobody's left
        return []
    return [Demand(wish[start:end], "looks", about=one.words, start=start) for (start, end), one in sides.items()]


def made(wish):
    """What a wish begins with, where that is no place that anybody knows: "make a frobnicary with two tables", "A frobnicary by the sea" """
    hit = MADE.match(wish)
    if not hit and (there := MADE_THERE.match(wish)) and not NOUN.search(there["what"]) and not DOING.search(there["what"]) and not AN_ITEM.search(there["what"]):
        return there
    if not hit and (alone := ALL_ALONE.match(wish)) and (alone["there"] is not None or insides.choices(alone["what"])):  # "A nest. Six eggs lie there"
        return alone
    if not hit and (hit := BEGINS.match(wish)) and (DOING.search(hit["what"]) or any(NOUN.search(wish, NEARBY.match(wish, hit.end()).end(), end) for begin, end in sentences(wish)[:1])):
        return None
    return hit


def doorway(words, way="", land=""):
    """The word for what one goes in by, under the open sky: a land has houses and caves, but no prisons, and a city has manholes. way: what is said of the way there, land: what that place is"""
    last = words.split()[-1].lower() if words.split() else ""
    if GRATE.search(f"{words} {way}") and land and (insides.fitting(titled(land), land, "") or [""])[0] == "tcn01":
        return "manhole"
    return last if HOUSES.search(last) else "cave" if UNDER.search(f"{last} {way}") else "house"


def event_of(wish):
    """A feast that is the place, as EVENT: its "what" and its "there", or None"""
    if event := EVENT.match(wish):
        return Feast(event["what"], event["there"], event.start("what"), event.end("what"), event.end())
    fair = ALL_FAIR.match(wish)
    return Feast(fair["what"], "village green" if not re.search(r"\b(?:town|city)\b", fair["what"], re.I) else "town square", *fair.span("what"), fair.end("what")) if fair else None


def first_place(wish, some):
    """(start, end) of the words for the place itself: those before the list of what is in it, or else the first ones that name any"""
    if event := event_of(wish):
        return event.start, event.end
    if (hit := made(wish)) and any(one.kind == "area" and one.start == hit.start("what") and one.end == hit.end("what") for one in some) and not NOUN.search(hit["what"]):
        return hit.span("what")
    if (green := GREEN.search(wish, *sentences(wish)[0])) and not NOUN.search(wish, 0, green.start("what")):  # it sounds as if it was there already, but nobody has named another place before
        return green.span("what")
    spoken = None
    folk = [(one.start, one.end) for one in some if one.kind in ("person", "looks", "thing", "loot", "talk", "rule")]  # what a letter tells of is no place here, and "a kitchen table" is no kitchen
    for begin, end in sentences(wish):
        for hit in NOUN.finditer(wish, begin, end):
            if hit[0][:1].isupper() and re.match(r"(?:\s+[A-Z][\w'’-]*){1,2}\s*,\s+an?\s", wish[hit.end():]):
                continue  # "Port Elm, a harbor village": the port is a part of its name
            if all(hit.end() <= a or hit.start() >= b for a, b in folk) and not re.match(r"['’]", wish[hit.end():]):
                start, end = phrase(wish, hit)
                if KNOWN.search(wish[:start] + wish[start:hit.start()]) and not re.search(r"\bof\s+an?\s", wish[start:end], re.I):
                    spoken = spoken or ((start, end) if begin == 0 and re.fullmatch(insides.PUBLIC, hit[0], re.I) else None)
                    continue  # "two guards stand at the gate" speaks of one that is there
                return start, end
    return spoken  # "A trial in the courthouse", and no other place in all of the wish


def first_of(pattern, wish):
    """Where the words for the place begin, if the wish begins with such a sentence, or -1"""
    return hit.start("what") if (hit := pattern.match(wish)) else -1


def past_all(wish, at):
    """Where it goes on after what a camp has: "a camp with three tents at the foot of a hill" """
    return hit.end() if (hit := WITH_ALL.match(wish, at)) else at


def others_by_name(wish, those):
    """[Site] with each further place that has a name of its own: "A tavern called A. Behind it lies a cave called B with three goblins" was one place, with the goblins in the tavern"""
    main = min(those, key=lambda site: (site.start, site.level)) if those else None
    if not main or main.level or main.lone or any(site.of.endswith(ships.HULL) for site in those):
        return those
    out = list(those)
    for noun in sorted([*NOUN.finditer(wish, main.end), *A_YARD.finditer(wish, main.end)], key=lambda hit: hit.start()):
        start, end = phrase(wish, noun)
        name = CALLED.match(wish, end)
        opens = is_open(noun[0]) or bool(OF_HOUSE.fullmatch(noun[0]))
        if not name or not (opens or A_PLACE_OF_ITS_OWN.fullmatch(noun[0])) or not re.match(r"(?:an?|the)\s", wish[start:end], re.I) or SAID_OF.search(A_WAY_TO.sub("", wish[:start])):
            continue
        if any(site.start <= start < site.end for site in out):
            continue
        words = re.sub(r"^the\s", "a ", wish[start:end], flags=re.I)
        said = re.sub(r"^the\s", "The ", name["name"])[:MOST].strip()
        begin, till = next((a, b) for a, b in sentences(wish) if a <= start < b)
        lead, after = wish[max(begin, main.end if begin <= main.start else 0):start], LIES_BY.search(wish, name.end(), till)
        its = begin <= main.start  # "A dungeon called A below the tavern called B": it is said of the first place where it lies
        under = re.search(r"\b(?:under|underneath|below|beneath)\b", lead, re.I) and not its or after and BELOW_IT.fullmatch(after["how"])
        over = its and re.search(r"\b(?:under|underneath|below|beneath)\s+$", lead, re.I)
        n = next(k for k, site in enumerate(out) if site.start == main.start)
        site = Site(said, start, name.end(), words, "", opens, own=True)
        land = next((k for k, one in enumerate(out) if one.outside and main.of.startswith(f"{one.name} > ")), None)
        if opens and (main.outside or main.of):
            before = next((one.name for one in reversed(out) if one.own and one.outside and one.start < start), "") if FROM_THERE.search(lead) else ""  # and not from the first place
            site = site._replace(road=before or (main.name if main.outside else out[land].name if land is not None else ""))
            if not site.road:
                continue
            out.append(site)
        elif opens:  # from there one comes in
            main = main._replace(of=f"{said} > {doorway(main.words)}")
            out[n:n + 1] = [site, main]
        elif main.outside:
            out.append(site._replace(of=f"{main.name} > {of_house(noun[0])}"))
        elif over and not main.of:
            main = main._replace(of=f"{said} > Stairs Down")
            out[n:n + 1] = [site, main]
        elif under:
            out.append(site._replace(of=f"{main.name} > Stairs Down"))
        else:
            hit = after or WAY_BY.search(wish, begin, start)
            if land is None and not hit:
                continue
            if land is None:  # two houses, and nobody has said what lies between them
                at = hit.start("how") if after else hit.start()
                yard = Site(outside_of(main), at, hit.end("how") if after else hit.end(), "a yard with grass", "", True)
                main = main._replace(of=f"{yard.name} > {doorway(main.words)}")
                out[n:n + 1] = [yard, main]
                land = n
            out.append(site._replace(of=f"{out[land].name} > {of_house(noun[0])}"))
    return out


def sites(wish, some):
    """[Site], in the order in which they have to be made"""
    return others_by_name(wish, told_places(wish, some))


def told_places(wish, some):
    """The same without those that only their names tell apart"""
    for one in some:  # what the camera of a cutscene sees is no place of its own
        if one.kind == "scene" and one.start >= 0:
            wish = f"{wish[:one.start]}{' ' * len(one.words)}{wish[one.start + len(one.words):]}"
    if ship := ships.spoken_of(wish):
        main = Site(titled(wish[slice(*ship)]), *ship, wish[slice(*ship)], outside=True)
        inner = ships.rooms_below(wish)
        return [main, Site("Below Deck", *inner[0][:2], ", ".join(ships.said(inner)) or "a cargo hold", f"{main.name} > {ships.HULL}")] if inner else [main]
    if not (first := first_place(wish, some)):
        return []
    words = wish[slice(*first)]
    kind = next((one.words for one in some if one.kind == "area" and one.start != first[0] and re.search(r"\b(?:interior|inside)\b", one.words, re.I)), "")  # "a dining hall ..., and make it a castle interior"
    whose = re.sub(rf"^(?:{demands.FIRST}\s+)+|(?:'s)?\s+(?:interior|inside)$|^(?:the\s+)?(?:inside|interior)\s+of\s+(?:an?|the)\s+", "", kind, flags=re.I)
    if both_there := next((hit for said in CASTLE_OVER if (hit := said.match(wish, first[0]))), None):
        village, castle = (re.sub(r"^the\s+", "", both_there[key], flags=re.I) for key in ("village", "castle"))
        article = lambda words: words[:1].lower() + words[1:] if re.match(r"an?\s", words, re.I) else f"{'an' if words[:1].lower() in 'aeiou' else 'a'} {words}"
        first, words = both_there.span(), f"{article(castle)} on a hill, {article(village)}"  # with "at its foot" behind it only the hill rose, and no castle
        return others_inside(wish, Site(titled(re.sub(r"^an?\s+", "", village, flags=re.I)), *first, words, outside=True))
    if over := TOWER_OVER.match(wish, first[0]):
        village = re.sub(r"^(?:the|an?)\s+", "", over["village"], flags=re.I)
        return others_inside(wish, Site(titled(village), *over.span(), f"{'an' if village[0].lower() in 'aeiou' else 'a'} {village}, {re.sub(r'^(?:the|an?)(?= )', 'a', over['tower'], flags=re.I)}", outside=True))
    low = BELOW.match(wish, first[1]) if OF_ANY_KIND.search(words) else None
    name = titled(f"{whose} {re.sub(rf'^(?:{demands.FIRST}[ ])+', '', words, flags=re.I)}" if whose and whose.lower() not in words.lower() else words)
    if re.search(r"\bbridge$", words, re.I) and (over := OVER.match(wish, first[1])):
        first, words = (first[0], over.end()), words + over[0]
    event = event if (event := event_of(wish)) and first[0] == event.start else None
    if event:
        name, words = titled(event.what), f"the {event.there}"
        words = re.sub(r"^the (?:small |big )?green$", "the village green", words, flags=re.I)
        if A_FAIR.search(event.what):  # it was a meadow with four houses, and nothing to buy or to see
            more = [*(["market stalls"] if not re.search(r"\bstalls?\b", wish, re.I) else []), *(["a stage"] if SHOWN_THERE.search(wish) and not re.search(r"\bstages?\b", wish, re.I) else [])]
            words += f" with {' and '.join(more)}" if more else ""
    low = None if low and A_CAMP.search(words) and re.fullmatch(r"(?:mountains|hills|cliffs)", low["what"], re.I) else low  # a camp in the mountains is among them, one in a mountain is inside of it
    if low:  # "a camp in a cave" is no camp under the open sky, and a hideout in the sewers is made of what sewers are made of
        first, words = (first[0], low.end()), f"{words} in the {'mines' if re.match('mountain|hill|cliff', low['what'], re.I) else 'sewers' if re.match('city|town|village|street', low['what'], re.I) else low['what']}"
    if (flows := flowing(wish, first[1]))[0]:
        first, words = (first[0], flows[1]), words + flows[0]
    main = Site(name, *first, words, outside=bool(event) or (is_open(name) or bool(in_the_land(wish, words, first[1])) or first[0] == first_of(MADE_THERE, wish) and not insides.fitting(name, words, "")) and not low)
    main = seen_from_outside(wish, main, some) or main
    out = [main]
    if way := WAYS.search(wish):
        return ways_out(wish, main, way)
    many, floors = LEVELS.search(wish), named_floors(wish, name)
    if not many and (under := beneath(wish, main)):
        return [main._replace(level=1), under]
    if LEVEL.search(wish) or many or floors:
        count = max(2, demands.number(many["many"], "x") if many else 2, *(level for *_, level in floors))
        up = goes_up(wish, name)
        names = [name, *(titled(f"{name[:MOST - 9]}, Level {n}") for n in range(2, count + 1))]
        land = None if main.outside else land_by(wish, main)
        return [main._replace(level=1, of=f"{land.name} > {doorway(main.words)}" if land else ""),
                *(Site(names[n - 1], *first, words, f"{names[n - 2]} > Stairs {'Up' if up else 'Down'}", main.outside and False, n) for n in range(2, count + 1)), *([land] if land else ())]
    if main.outside:
        return others_inside(wish, main)
    if len(out := under_another(wish, main)) > 1:
        return further(wish, out, out[-1])
    out = in_its_land(wish, on_a_hill(wish, around(wish, main)))
    return further(wish, out, out[-1])


def others_inside(wish, main):
    """A land under the open sky, and all the houses in it of whose inside something is told -> [Site]"""
    out = further(wish, [main, *houses(wish, main)], main)  # first: "under the tavern there is a cellar" says where the cellar is that "In the cellar is a chest" only speaks of
    for hit in INTO.finditer(wish):  # what is told of the inside of a building that stands there
        noun = NOUN.search(hit["what"] or "")
        if noun and hit.start() > main.end and not is_open(noun[0]) and not any(noun[0].lower() in one.words.lower() for one in out[CASTLE_ON_TOP.search(main.words) is not None:]):
            start = hit.start("what")
            out.append(Site(titled(hit["what"]), start, hit.end("what"), hit["what"], f"{main.name} > {noun[0].lower()}"))
    if CASTLE_ON_TOP.search(main.words):
        out = [one._replace(of=f"{main.name} > castle") if one is not main and A_CASTLE.search(one.words) else one for one in out]
    return out


def under_another(wish, main):
    """The place above and the one below it: "a crypt under a church" -> [Site, Site]. The church came to stand in the crypt, and of "a dungeon under a castle" nobody made the castle"""
    lies = None if main.outside or main.of or not DEEP.search(main.words) else BENEATH.match(wish, main.end)
    noun = NOUN.search(wish, lies.end()) if lies else None
    if not noun or not STANDS_ABOVE.fullmatch(noun[0]) or not re.fullmatch(r"an?\s+(?:[\w'’-]+\s+){0,3}", wish[lies.end():noun.start()], re.I):
        return [main]
    end = phrase(wish, noun)[1]
    words = wish[lies.end():end]
    above = Site(titled(words), lies.end(), end, words, "", is_open(noun[0]))
    return [above, main._replace(of=f"{above.name} > {doorway(main.words) if above.outside else 'Stairs Down'}")]


def goes_up(wish, name):
    return bool(re.search(r"tower|house|inn|tavern|castle|keep|manor|mansion|villa|palace|school|library", name, re.I)) and not re.search(r"\b(?:cellar|below|dungeon)", wish, re.I)


def named_floors(wish, name):
    """[(start, end, level)] of the floors that a wish tells of one by one, if there is more than one: "On the ground floor is a shop. The top floor is a bedroom". The first is where one comes in"""
    those = [hit for hit in FLOOR.finditer(wish) if not re.search(r"\b(?:to|from|of|until)\s*$", wish[:hit.start()], re.I)]
    said, up = [hit["which"].lower() for hit in those], goes_up(wish, name)
    count = {word: n + ("ground" in said) for n, word in enumerate(("first", "second", "third", "fourth", "fifth"), 0 if "ground" in said and "first" not in said else 1)} | {"ground": 1, "middle": 2}
    if "ground" in said and "first" not in said:  # then the second one is the one above it
        count |= {word: n for n, word in enumerate(("second", "third", "fourth", "fifth"), 2)}
    many, most = LEVELS.search(wish), max([count[word] for word in said if word in count], default=1)
    far = max(demands.number(many["many"], "x"), most) if many else most + any(word in ("top", "upper", "uppermost", "highest", "last", "bottom", "lower", "lowest") for word in said)
    count |= dict.fromkeys(("top", "upper", "uppermost", "highest"), far if up else 1) | dict.fromkeys(("bottom", "lower", "lowest"), 1 if up else far) | {"last": far}
    return [(hit.start(), hit.end(), count[hit["which"].lower()]) for hit in those] if far > 1 else []


def land_by(wish, main):
    """The Site under the open sky beside a building of which a sentence of its own tells: "The marsh behind the tower has a boardwalk", or None. From there one comes in"""
    for hit in LAND_BY.finditer(wish, main.end):
        if is_open([*NOUN.finditer(hit["what"])][-1][0]) and (not hit["by"] or re.search(rf"\b{re.escape(hit['by'])}\b", main.words, re.I)):
            return Site(titled(hit["what"]), hit.start("what"), hit.end("what"), hit["what"], "", True)
    return None


def beneath(wish, main):
    """The Site below another one, where a sentence tells of both: "an excavation: above a camp with three tents, below a temple with an altar" """
    those = both(wish)
    down = next((hit for hit in those if hit["down"]), None)
    if not down or not any(hit["up"] for hit in those):
        return None
    noun = NOUN.search(wish, down.end())
    if not noun or is_open(noun[0]) or not main.outside and not DEEP.search(noun[0]) or re.search(r"[,.;:!?\n]", wish[down.end():noun.start()]):
        return None
    start, end = phrase(wish, noun)
    start = max(start, down.end())
    words = wish[start:end].strip()
    return Site(titled(words), end - len(words), end, words, f"{main.name} > {'cave' if main.outside else 'Stairs Down'}", False, 2)


def both(wish):
    """The words that tell what lies above and what below, of those sentences that tell of both"""
    out = []
    for begin, end in sentences(wish):
        those = [hit for hit in BOTH.finditer(wish, begin, end)]
        if any(hit["up"] for hit in those) and any(hit["down"] for hit in those):
            out += those
    return out


def seen_from_outside(wish, main, some):
    """The land in which a building stands of which nothing else is told: "A tower on a hill". Nobody speaks of its inside then, but that was all that was made, and neither tower nor hill were to be seen.
    None if somebody or something is there, too: a miller sleeps in the mill"""
    lies = None if main.outside or main.level else OUT_IN.match(wish, main.end)
    land = NOUN.search(wish, lies.end()) if lies else None
    if not land or not is_open(land[0]) or not re.fullmatch(r"an?\s+(?:[\w-]+\s+){0,3}", wish[lies.end():land.start()], re.I) or ROCK.match(wish, lies.end()) and re.search(r"\b(?:in|inside|within)\s*$", lies[0], re.I):
        return None
    end = phrase(wish, land)[1]
    if any(one.kind in ("person", "thing", "room", "doing", "talk", "way") and not (main.start <= one.start < end) or one.kind == "area" and one.start >= end for one in some):
        return None
    words = wish[lies.end():end]
    if not OUTDOORS.search(main.words) and not (A_CASTLE.search(main.words) and ON_A_HILL.match(wish, main.end)) or re.search(r"towers?$", main.words, re.I) and insides.fitting(titled(words), words, "")[0] == "tcn01":  # no tileset has a building for a post office, and the city a tower only on a slope
        return None
    return Site(titled(words), lies.end(), end, words, outside=True, lone=(main.start, main.end))


def on_a_hill(wish, those):
    """The hill on which a house stands of which more is told, and the house behind its door: "a hut on a hill. Inside are shelves" -> [Site, Site]. Nobody made the hill. those: what around() says"""
    main = those[-1]
    if not (hill := ON_A_HILL.match(wish, main.end)) or not (OUTDOORS.search(main.words) or A_CASTLE.search(main.words)):
        return those
    if len(those) > 1:  # what lies outside lies on the hill
        return [those[0]._replace(words=f"{those[0].words}, {hill['hill']}"), main] if not re.search(r"\bhill\b", those[0].words, re.I) else those
    land = Site(titled(hill["hill"]), hill.start("hill"), hill.end("hill"), hill["hill"], "", True)
    return [land, main._replace(of=f"{land.name} > {main.words.split()[-1].lower()}")]


def outside_of(main):
    """ "Outside the Temple", and not "Outside the God" for the temple of the drowned god"""
    return f"Outside the {titled(re.split(r'\s+(?:of|on|in|at|by|from|with)\s', main.words)[0]).split()[-1]}"


# The open country in which a building lies. A city is none: who wants "a tavern in the city" wants the tavern
ITS_LAND = re.compile(r"(?:\s+(?:that|which))?(?:\s+(?:stands?|lies|sits?|is))?\s+(?:(?:high|deep|far|somewhere|hidden|alone|lonely)\s+(?:up\s+)?)?(?:at\s+the\s+(?:edge|foot|heart)\s+of|in|at|by|near|beside|on(?=\s+(?:the|an?)\s+(?:[\w-]+\s+)?cliffs?\b))\s+"
                      r"(?P<land>(?P<first>the|an?)\s+(?:(?!(?:of|and|with)\b)[\w-]+\s+){0,2}?(?P<noun>forest|woods|mountains|hills|cross ?roads|desert|jungle|swamp|lake|countryside|wilderness|moors|fields|meadows?|coast|shore|beach|sea ?side|sea ?shore|sea|cliffs?|green hill))\b(?!\s*['’-]|\s+(?:of|inn|road|people|folk|tribe)\b)", re.I)
DOOR_OF = ((r"monastery|abbey|priory|convent|cloister|nunnery|church|cathedral|chapel|temple|shrine", "church"), (r"inn|tavern|hut|cottage|cabin|lodge|barn|farmhouse|house|lighthouse|(?:watch)?tower|(?:wind)?mill", ""), (r"manor|mansion|villa|orphanage|hospital|school|academy", "house"))  # as what it stands there


def in_its_land(wish, those):
    """"An inn in the forest. A hunter tells a story at the bar": the forest was told as something that nobody heard, and there was only the inside. those: what on_a_hill() says -> the land with the building on it, and what lies behind its door"""
    main = those[-1]
    noun = re.sub(r"\W+$", "", main.words).split()[-1].lower() if re.search(r"\w", main.words) else ""
    door = next((word or noun for said, word in DOOR_OF if re.fullmatch(said, noun)), "")
    if not door or main.outside or main.level or main.of and len(those) < 2 or re.search(r"\b(?:inside|interior)\b", wish[:main.end], re.I) or not (land := ITS_LAND.match(wish, main.end)):
        return those
    words = land["land"] if re.match(r"an?\b", land["land"], re.I) else re.sub(r"^the\s+", "" if re.search(r"(?:s|wilderness|countryside|sea ?side|sea ?shore)$", land["noun"], re.I) else "a ", land["land"], flags=re.I)
    words = re.sub(r"\bsea$", "coast", words, flags=re.I)  # nobody builds in the sea
    if re.search(r"\bcliffs?$", words, re.I) and (noun == "lighthouse" or re.search(r"\b(?:sea|ocean|shores?|beach|coast|waves|surf|ship ?wrecks?|ships?|gulls?)\b", wish, re.I)):
        words = "a coast with cliffs"  # it was a rock by a pond
    if len(those) > 1:  # what lies outside lies in it
        return those if re.search(rf"\b{land['noun']}\b", those[0].words, re.I) else [those[0]._replace(words=f"{those[0].words}, {words}"), *those[1:]]
    there = Site(titled(land["land"]), land.start("land"), land.end("land"), words, "", True)
    return [there, main._replace(of=f"{there.name} > {door}")]


def around(wish, main):
    """The place under the open sky before a building of which a wish tells what is outside, with the building behind it: "a lighthouse on a rocky coast. .. Outside a boat lies on the beach" -> [Site, Site]. A
    building in a mountain has none"""
    lies = LIES.match(wish, main.end)
    if lies and ROCK.match(wish, lies.end()) and re.search(r"\b(?:in|inside|within)\s*$", lies[0], re.I):
        return [main._replace(end=ROCK.match(wish, lies.end()).end())]
    before = next(((noun, phrase(wish, noun)) for hit in IN_FRONT.finditer(wish, main.end) if (noun := NOUN.search(wish, hit.end())) and is_open(noun[0]) and demands.whole(wish, noun.start()) <= hit.end()), None)
    if before and not OUT.search(wish, main.end):
        (start, end) = before[1]
        site = Site(titled(wish[start:end]), start, end, wish[start:end], "", True)
        return [site, main._replace(of=f"{site.name} > {doorway(main.words)}")]
    if not OUT.search(wish, main.end) and (land := land_by(wish, main)):
        return [land, main._replace(of=f"{land.name} > {doorway(main.words)}")]
    if not (out := OUT.search(wish, main.end) or not UNDER.search(main.words) and (GARDEN.search(wish, main.end) or WITH_A_YARD.match(wish, main.end))):
        if not (out := WAITS_OUT.search(wish, main.end)):
            return [main]
        shore = re.search(r"\b(?:boats?|rowboats?|rafts?|ferry|canoes?|barges?|pier)\b", re.split(r"[.;!?\n]", wish[out.end():])[0], re.I)  # it lies in water
        site = Site(outside_of(main), out.start("out"), out.end("out"), "a meadow, a lake" if shore else "a yard with grass", "", True)
        return [site, main._replace(of=f"{site.name} > {doorway(main.words)}")]
    there = OUT_THERE.match(wish, out.end("out"))
    noun = NOUN.search(wish, there.end()) if there else None
    noun = OF_HOUSE.match(wish, there.end()) if there and OF_HOUSE.match(wish, there.end()) else noun if noun and is_open(noun[0]) and re.fullmatch(r"(?:[\w'’-]+\s+){0,2}", wish[there.end():noun.start()]) else None
    land = NOUN.search(wish, lies.end()) if lies else None
    if land and is_open(land[0]) and re.fullmatch(r"an?\s+(?:[\w-]+\s+){0,3}", wish[lies.end():land.start()], re.I):
        words = wish[lies.end():phrase(wish, land)[1]]  # "a snowy forest" is more than snowy
        site = Site(titled(words), lies.end(), lies.end() + len(words), words, "", True)
    elif out["out"].lower() != "outside":
        site = Site(titled(f"{main.name.split()[-1]} {out['out']}"), out.start("at" if "at" in out.re.groupindex else "out"), out.end("out"), f"a {out['out'].lower().removesuffix('s')}", "", True)
    elif noun:
        end, words = phrase(wish, noun)[1], wish[there.end():phrase(wish, noun)[1]]
        site = Site(titled(f"{main.name.split()[-1]} {words}" if OF_HOUSE.fullmatch(words) else words), out.start("out"), end, f"{'an' if words[:1].lower() in 'aeiou' else 'a'} {words}", "", True)
    else:
        site = Site(outside_of(main), out.start("out"), out.end("out"), "a yard with grass", "", True)
    return [site, main._replace(of=f"{site.name} > {doorway(main.words)}")]


WITH_WHOM = re.compile(r"\s+with\s+[^.;:,!?\n]*?\s(?:in|inside)\s+(?:it|them)\b(?!\s+(?:and|or)\b)", re.I)  # "a hut with an old witch in it"
NIGHTLY = re.compile(r"\b(?:(?:at|by|every|each|until)\s+night|(?:during|in)\s+the\s+(?:night|evening)|after\s+(?:dark|sunset|dusk|nightfall)|when\s+(?:it\s+is\s+dark|night\s+falls))\b", re.I)
SAID_OF = re.compile(r"\b(?:tells?|says?|asks?|speaks?|sings?|knows?|warns?|rumou?rs?|stor(?:y|ies)|keys?|ways?|doors?)\b[^.;!?\n]*\b(?:about|of|that|how|to|whether|for|what|who|where)\b[^.;!?\n]*$|[\"“][^\"”]*$", re.I)


PART_IN = rf"(?:\b(?:in|inside)\s+(?:the|an?|its|one of the)\s+(?:[\w'’-]+\s+){{0,2}}?(?:{roomsense.NAMED})|\b(?:at|behind|by|near|before)\s+(?:the|a|its)\s+(?:bar|counter|hearth|fireplace|stove))\s+(?:of|in|inside)"  # "in the kitchen of the inn"


def in_there(wish, at, noun, end=None):
    """[(start, end)] of what is told of the inside of a building that was named before: "A village with an inn. A cook works in the inn." Where somebody only sleeps at night isn't where they are"""
    out = []
    for hit in re.compile(rf"(?:{PART_IN}|\b(?:in|inside))\s+(?:the|this|that)\s+(?:[\w'’-]+\s+)?{re.escape(noun)}\b(?!\s*['’]|\s+(?:yard|garden|courtyard|door|roof|window|wall|gate|sign|keeper)s?\b)", re.I).finditer(wish, at, len(wish) if end is None else end):
        begin, till = next((a, b) for a, b in sentences(wish) if a <= hit.start() < b)
        cuts = [cut for cut in CLAUSES.finditer(wish, begin, till)]
        first = max((cut.end() for cut in cuts if cut.end() <= hit.start()), default=begin)
        last = next((cut.start() for cut in cuts if cut.start() >= hit.end() and not (IN_ITS_ROOM.search(wish[cut.start():till]) or INDOORS.search(wish[cut.end():till]) or OF_A_HOUSE.search(wish[cut.end():till]))), till)
        if not NIGHTLY.search(wish, first, last) and not SAID_OF.search(wish[first:hit.start()]):
            out.append((first, last))
    return out


OF_A_HOUSE = re.compile(rf"\bin\s+(?:the|its)\s+(?:[\w'’-]+\s+)??(?:{roomsense.NAMED})(?![\w'’-])", re.I)
A_BUILDING = re.compile(r"houses?|huts?|cottages?|cabins?|farmhouses?|inns?|taverns?|temples?|church(?:es)?|smith(?:y|ies)|(?:wind|water)?mills?|barns?|stables?|towers?|lighthouses?|castles?|palaces?|manors?|town ?halls?|guild ?halls?|schools?|prisons?|barracks|caves?|crypts?", re.I)
CLAUSES = re.compile(r"(?:,\s+(?:and|but|while)|;(?:\s+(?:and|but|while))?|\bwhile)\s+(?=(?:an?|the|his|her|its|their|\d+|two|three|four|five|six|seven|eight|nine|ten|twelve|some|several|many|in|at|on)\s)", re.I)  # where another one is told of
A_YARD = re.compile(rf"\b(?:{OF_HOUSE.pattern})(?=\s+(?:called|named)\s)", re.I)  # "a yard called the Cooper's Yard": else it is a part of its house
A_WAY_TO = re.compile(r"\b(?:doors?|ways?)\s+(?:leads?|leading|opens)\s+(?:out\s+)?(?:to|into|onto)\s+$", re.I)  # "Its back door leads to": nobody tells of a door there, one goes through it
FROM_THERE = re.compile(r"\bfrom\s+(?:there|here|it)\b", re.I)
THE_ROAD = re.compile(r"\s*(?:[,;]\s*(?:and\s+)?|\band\s+)(?:an?|the)\s+(?:[\w-]+\s+){0,2}?(?:road|path|way|trail|track|lane|street|bridge|door|gate|tunnel)\b[^.;!?\n]*$", re.I)  # "with a smith, and a road leads to a forest called C": the smith has no road
THE_WAY_OUT = re.compile(r"(?:^|(?<=[.;,!?\n])|(?<=\sand))\s*(?:and\s+)?(?P<way>(?:from\s+(?:there|here|it)\s+)?(?:an?|the|its|one)\s+(?:[\w-]+\s+){0,2}?(?:roads?|paths?|ways?|trails?|tracks?|lanes?|streets?|doors?|gates?|bridges?)\s+"
                         r"(?:leads?|goes|opens)\s+(?:from\s+(?:there|here|it)\s+)?(?:out\s+)?(?:to|into|onto))\s+$", re.I)  # "A road leads from there to": it was a room of the tavern
LIES_BELOW = re.compile(r"\s+(?:(?:that|which)\s+)?(?:(?:lies|lie|is|stands?)\s+)?(?:(?:just|right|deep|far|hidden)\s+)?(?:under|underneath|below|beneath|behind|beside|near|next\s+to|above|in|inside)\s+$", re.I)  # "with two skeletons below the tavern called B"
OF_THE_LATEST = re.compile(r"\s*(?:(?:there|they|he|she|it|its|inside|in (?:it|there))\b(?!\s+(?:is|was)\s+(?:an?\s+)?(?:night|day|noon|dawn|dusk|evening|morning|midnight|rain\w*|snow\w*|windy|foggy|storm\w*)\b)|[^.;!?\n]*?(?<!from )(?<!over )\bthere\b(?!\s+(?:is|are|was|were|stands?|lies?)\b))", re.I)
HAS_ITSELF = re.compile(r"(?:\s*,?\s*(?:called|named)\s+(?:[Tt]he\s+)?[A-Z][\w'’-]*(?:\s+(?:(?:of|and|the)\s+)*[A-Z][\w'’-]*)*)?\s+(?:has|holds|hides|houses)\b")  # "The inn called the Salt Lantern has a cook"
WAY_BY = re.compile(r"\b(?:leads?|leading|goes|behind|beside|next to|near|beyond|below|beneath|under|underneath|above|opens)\b", re.I)  # how one place lies to another
LIES_BY = re.compile(r"\s+(?:(?:that|which)\s+)?(?:lies|lie|is|stands?)\s+(?:(?:just|right|deep|far|not far|hidden)\s+)?(?P<how>behind|beside|next to|near|beyond|below|beneath|under|underneath|above)\s+(?:it|(?:the|this)\s+[\w'’-]+)(?=\s*(?:[.,;:!?\n]|$|and\b|with\b))", re.I)  # "A cave called Drip Hollow with three goblins lies behind the tavern"
A_PLACE_OF_ITS_OWN = re.compile(rf"(?:{A_BUILDING.pattern}|{STANDS_ABOVE.pattern}|vaults?|caverns?|mines?|sewers?|tombs?|catacombs?|dungeons?|hideouts?|lairs?|dens?)", re.I)


def behind(of):
    """The same for the call: a village has many houses, and none of them says that it is the hut of the witch"""
    return re.sub(r"> (?=(?:house|hut|cottage|cabin|farmhouse)$)", "> any ", of)


def of_house(noun):
    """The word by which a land knows the house: no land has a smithy, and few a mill"""
    return noun.lower() if HOUSES.search(noun) or re.search(r"mill$", noun, re.I) else doorway(noun)


def houses(wish, main):
    """[Site] of the buildings that are places of their own, though nobody goes into them yet: one with a name, and one below or above which something lies"""
    out = []
    for noun in NOUN.finditer(wish, main.end):
        enter = ENTERED.match(wish, noun.end())
        if enter and any(enter.start() < other.start() < enter.end() for other in NOUN.finditer(wish, noun.end(), enter.end())):
            enter = None  # that is said of what is named behind it
        building = A_BUILDING.fullmatch(noun[0]) and not re.search(r"\b(?:under|underneath|below|beneath|down|leads?|leading)\b[^.;!?\n]*$", wish[:noun.start()], re.I)  # what lies under the inn is reached from there
        unknown = building and not re.search(rf"\b{re.escape(noun[0])}\b", wish[main.end:noun.start()], re.I) and re.search(rf"(?:{PART_IN}|\b(?:in|inside))\s+the\s+(?:[\w'’-]+\s+)?$", wish[:noun.start()], re.I) and in_there(wish, max(0, noun.start() - 60), noun[0])  # "A village. A smith works in the smithy"
        inside = unknown or building and (WITH_WHOM.match(wish, noun.end()) or in_there(wish, noun.end(), noun[0]))
        own = inside or enter or LABEL.search(wish, noun.end()) and any(naming_of(hit["what"]) == naming_of(noun[0]) for hit in LABEL.finditer(wish, noun.end()))
        if not (own and not is_open(noun[0])) and (not insides.ROOF.search(noun[0]) or not HOUSES.search(noun[0])) or is_open(noun[0]) or any(noun[0].lower() in one.words.lower() for one in out):
            continue
        start, end = phrase(wish, noun)
        name, words = CALLED.match(wish, end), wish[start:end]
        said = name["name"] if name else signs.of(wish, start)
        if unknown:
            out.append(Site(titled(words), start, end, words, f"{main.name} > {of_house(noun[0])}"))
            continue
        if not KNOWN.search(wish[:start]) and (own or said or re.search(rf"\b(?:under|underneath|below|beneath|above)\s+the\s+{re.escape(noun[0])}\b", wish[end:], re.I) or HOLDS.match(wish, end)):
            out.append(Site(said[:1].upper() + said[1:MOST] if said else titled(words), start, name.end() if name else end, words, f"{main.name} > {of_house(noun[0]) if inside else doorway(words)}"))
    return out


def further(wish, out, main):
    """[Site] with those that are told in a sentence of their own: "Below is the vault", "a tunnel leads to the river", "There one finds the bandits' cave", "a hut on a hill. Inside are shelves" """
    for hit in FROM.finditer(wish, main.end) if not main.outside and not main.of else ():  # where one comes from is told, too
        noun = NOUN.search(wish, hit.end())
        if noun and is_open(noun[0]) and re.fullmatch(r"(?:(?:an?|the)\s+)?(?:[\w-]+\s+){0,2}", wish[hit.end():noun.start()], re.I):
            start, end = phrase(wish, noun)
            words = wish[start:end]
            main = main._replace(of=f"{titled(words)} > {doorway(main.words, hit['by'], words)}")
            out = [Site(titled(words), start, end, words, "", True), main, *out[1:]]
            break
    for hit in FURTHER.finditer(wish, main.end):
        stop = re.compile(r"[,.;:!?\n]|\b(?:where|with|who|which|that|and|behind|under|beside)\b", re.I).search(wish, hit.end())
        if not (noun := NOUN.search(wish, hit.end(), stop.start() if stop else len(wish))) or re.match(r"(?:gate|wall|yard|pass|square)", noun[0], re.I):
            continue
        start, end = phrase(wish, noun)
        words, opens = wish[start:end], is_open(noun[0])
        if any(re.search(rf"\b{re.escape(noun[0])}\b", one.words, re.I) for one in out) or opens and (main.outside or main.of):
            continue  # from one place under the open sky to the next nobody goes through a door
        if opens:  # from there one comes in
            out = [Site(titled(words), start, end, words, "", True), main._replace(of=f"{titled(words)} > {doorway(main.words, wish[clause_from(wish, hit.start()):hit.end()])}"), *out[1:]]
            main = out[1]
            continue
        clause = wish[clause_from(wish, hit.start()):hit.end()]
        if not main.outside and not (hit["how"] or hit["by"] or hit["under"] or hit["over"] or clause.lower().split()[0] == "under" or STAIRS.search(clause) or DEEP.search(noun[0])):
            continue  # "a door leads to the kitchen" is a room of the same house
        if not main.outside and re.search(r"\b(?:steps|staircase)\b", clause, re.I) and re.fullmatch(r"(?:halls?|chambers?|rooms?)", noun[0], re.I) and not re.search(r"\b(?:tower|house|inn|tavern|cellar)\b", main.words, re.I):
            continue  # "Wide steps lead down to a hall with six pillars": the temple goes on there
        up = hit["over"] or "up" in (hit["how"], hit["by"]) or re.search(r"\b(?:attic|loft)", noun[0], re.I)
        house = next((one for one in out[1:] if main.outside and re.search(rf"\b(?:{re.escape(one.name)}|the\s+{re.escape(one.words.split()[-1])})\b", clause, re.I)), None)  # "under the tavern there is a cellar"
        out.append(Site(titled(words), start, end, words, f"{(house or main).name} > {doorway(noun[0], clause) if main.outside and not house else 'Stairs Up' if up else 'Stairs Down'}"))
    for hit in RUINS.finditer(wish, main.end) if main.outside and not re.search(r"\bruins?\b", main.words, re.I) else ():
        if not any(re.search(r"\bruins?\b", one.words, re.I) for one in out):
            out.append(Site(titled(hit["what"]), hit.start("what"), hit.end("what"), hit["what"], f"{main.name} > cave"))
    if not main.outside:
        for hit in sorted([*STOREY.finditer(wish, main.end), *HAS_BELOW.finditer(wish, main.end)], key=lambda hit: hit.start()):
            start, words = hit.start("what"), hit["what"]
            if not is_open(words) and not any(words.lower().split()[-1] in one.words.lower() for one in out):
                out.append(Site(titled(words), start, hit.end("what"), words, f"{main.name} > Stairs {'Down' if hit.re is HAS_BELOW or hit['below'] else 'Up'}"))
    if main.outside:
        for hit in WITHIN.finditer(wish, main.end):
            those = [noun for noun in NOUN.finditer(wish, main.start, hit.start()) if insides.ROOF.search(noun[0]) and not is_open(noun[0])]
            if those and not any(those[-1][0].lower() in one.words.lower() for one in out[1:]):
                start, end = phrase(wish, next(noun for noun in those if noun[0].lower() == those[-1][0].lower()))  # by the name that it got first
                out.append(Site(titled(wish[start:end]), start, end, wish[start:end], f"{main.name} > {doorway(those[-1][0])}"))
    return out


def clause_from(wish, at):
    return max(wish.rfind(mark, 0, at) for mark in ".;!?\n") + 1


def ways_out(wish, main, way):
    """A hideout with several ways out: what lies in the open comes first, for from there one goes in"""
    goals, at = [], way.start("list")
    for part in re.finditer(r"[^,]+?(?=,|\s+and\s+|$)", way["list"]):
        goes, start = GOES.match(part[0]), at + part.start()
        if goes:
            goals.append((titled(goes["goal"]), start + goes.start("goal"), start + goes.end(), goes["goal"], goes["way"] or ""))
        elif SECRET.search(part[0]):
            words = re.sub(r"^\s*(?:and\s+)?", "", part[0])
            goals.append(("Secret Way Out", start + len(part[0]) - len(words), start + len(part[0]), words, "secret"))
    before = next((one for one in goals if is_open(one[0])), None)
    door = titled(main.words).split()[-1].lower()
    sea = re.search(r"\bby (?:the|an?) (?:[\w-]+ )?(?:sea|lake|river|ocean|water)\b", wish, re.I)
    out = [Site(before[0], before[1], before[2], before[3] + (f" {sea[0]}" if sea else ""), "", True), main._replace(of=f"{before[0]} > {door}")] if before else [main]
    other = "up" if any(one[4] == "down" for one in goals) else "down"  # a cave has stairs both ways, and the secret ones are those that nobody speaks of
    return out + [Site(goal, a, b, words, f"{main.name} > stairs {way if way in ('up', 'down') else other}") for goal, a, b, words, way in goals if not before or goal != before[0]]


def belongs(wish, those):
    """-> of(where something is said): the name of its place, "" for all of them"""
    if len(those) == 2 and those[1].of.endswith(f"> {ships.HULL}"):
        return ships.belongs(wish, *(one.name for one in those))
    spans, stays, here = [(hit.start("by"), hit.end(), those[0].name) for hit in FROM.finditer(wish) if those[0].outside and any(hit.end() == one.start for one in those[:1])], "", those[0].name if len(those) == 1 or not those[0].level else ""
    main = next((one for one in those if one.start == min(other.start for other in those)), those[0])
    here = "" if main.level else main.name
    past = lambda site: site.end + len((re.match(r"(?:\s+(?:behind|beside|below|under|near|next to)\s+(?:the|an?|its)\s+[\w'’-]+)?", wish[site.end:], re.I))[0])  # "the crypt behind the chapel": the chapel isn't in it
    goes = {past(site): site.name for site in those if not site.level and site is not main for end in [max((hit.end() for hit in FURTHER.finditer(wish, 0, site.end) if hit.end() <= site.start < hit.end() + 40 and not re.search(r"[.;!?\n]", wish[hit.end():site.start])), default=0)] if end}
    marks, floors = both(wish) if main.level else [], named_floors(wish, main.name) if main.level else []
    level_of = {one.level: one.name for one in those if one.level}
    around_it = next((one for one in those if one.outside and not main.outside and main.of.startswith(f"{one.name} > ")), None)
    rooms = [room.start("at") for room in IN_ITS_ROOM.finditer(wish) if around_it and not any(room["room"].lower().split()[-1] in one.words.lower().split() for one in those)]
    latest = ""  # the place with a name of its own that the sentence before told of
    for begin, end in sentences(wish):
        hit = INTO.match(wish, begin)
        if latest and OF_THE_LATEST.match(wish, begin):  # "Behind it lies a cave called B. Three goblins sit there"
            spans.append((begin, end, latest))
            continue
        latest = ""
        inner = [one for one in those if one is not main and not one.outside and one.of.startswith(f"{main.name} > ")] if main.outside and not main.level else ()
        its = [(one.end, WITH_WHOM.match(wish, one.end).end(), one.name) for one in inner if begin <= one.start < end and WITH_WHOM.match(wish, one.end)]
        its += [(a, b, one.name) for one in inner if not hit and (one.end < begin or begin <= one.start < end and re.match(r"the\b", one.words, re.I)) for a, b in in_there(wish, begin, one.words.split()[-1], end)]
        if its := [one for n, one in enumerate(sorted(its)) if all(one[0] >= other[1] for other in sorted(its)[:n])]:  # "a smith works in the smithy, and in the hut lives a witch" are two of them
            spans += [span for (a, b, name), after in zip(its, [*(a for a, *_ in its[1:]), end]) for span in ((a, b, name), (b, after, here))]
            spans.append((begin, its[0][0], here))  # "A guard stands at the well, and a cook works in the inn"
            continue
        if named := sorted((one for one in those if begin <= one.start < end and (one.own or one is not main and not one.level and not wish[begin:one.start].strip() and HAS_ITSELF.match(wish, past(one)))), key=lambda one: one.start):  # what comes behind the name of a place is there
            spans.append((begin, named[0].start, here))
            spans += [(one.start, after, one.name) for one, after in zip(named, [*(one.start for one in named[1:]), end])]
            latest = named[-1].name if named[-1].own and begin > main.start else ""
            continue
        inside = [(at, main.name) for at in rooms if begin <= at < end]
        by_name = [one for one in those if one is not main and not one.level and len(one.name.split()) > 1 and re.search(rf"\b(?i:in|inside|within|at)\s+(?:[Tt]he\s+)?{re.escape(re.sub(r'^The ', '', one.name))}(?![\w'’-])", wish[begin:end])]
        if len(by_name) == 1 and not begin <= by_name[0].start < end and here != by_name[0].name and not re.search(r"[;,]\s+(?:and|but|while)\b", wish[begin:end]):
            spans.append((begin, end, by_name[0].name))  # "an inn called the Stone Lion Inn. A bard sings in the Stone Lion Inn"
            continue
        if inside:
            turns = sorted([*inside, *((out.start(), around_it.name) for out in IN_ITS_YARD.finditer(wish, begin, end))])
            spans.append((begin, turns[0][0], here if wish[begin:turns[0][0]].strip() else turns[0][1]))
            spans += [(at, after, name) for (at, name), after in zip(turns, [*(at for at, _ in turns[1:]), end])]
            here = turns[-1][1]
            continue
        if site := next((one for one in those if one.outside and one is not main and begin <= one.start and not wish[begin:one.start].strip()), None):
            spans.append((begin, end, site.name))  # "The marsh behind the tower has a boardwalk"
            continue
        if its := [one for one in floors if begin <= one[0] < end]:
            leads = [bool(re.search(r"(?:^|[,;:]|\b(?:and|while|but))\s*$", wish[begin:start], re.I)) for start, *_ in its]
            at = [start if first else begin if not k else its[k - 1][1] for k, ((start, *_), first) in enumerate(zip(its, leads))]  # "A cook sleeps on the second floor": all of that is there
            spans += [(begin, at[0], stays or here), *((start, after, level_of[level]) for start, after, (*_, level) in zip(at, [*at[1:], end], its))]
            stays = level_of[its[-1][2]] if leads[-1] else stays
            continue
        if mine := [mark for mark in marks if begin <= mark.start() < end]:
            spans.append((begin, mine[0].start(), here))
            spans += [(mark.start(), after, those[0 if mark["up"] else 1].name) for mark, after in zip(mine, [*(mark.start() for mark in mine[1:]), end])]
            stays = those[0 if mine[-1]["up"] else 1].name
            continue
        if site := next((one for one in those if one is not main and one.of and (ruins := RUINS.match(wish, begin)) and ruins.start("what") == one.start), None):
            spans.append((begin, end, site.name))
            continue
        if main.outside and not main.level and here != main.name and not hit and ALL_AROUND.match(wish, begin):
            here = main.name  # "It is noon, with wind over the dunes" isn't told of the inn
        if not main.level and (label := LABEL.match(wish, begin)) and (site := next((one for one in those if naming_of(label["what"]) in (naming_of(one.words), naming_of(re.split(r"\s+(?:of|in|on|at)\s+", one.words)[0]))), None)):
            here = site.name  # "Square: a well. Chapel: an altar": and so it goes on until the next one
            spans.append((begin, end, here))
            continue
        if (turn := next((at for at in goes if begin <= at < end), 0)) and not main.level:  # what comes after "leads to the cellar" lies there, and what stands before it does not
            spans += [(begin, turn, here), (turn, end, goes[turn])]
            continue
        if WITHIN.match(wish, begin) and (site := next((one for one in reversed(those) if one.start < begin and not one.outside and one is not main and not one.level), None)):
            spans.append((begin, end, site.name))
            continue
        if not hit and not main.level and (site := next((one for one in those if one is not main and not one.outside and begin < one.start < end and re.search(r"\b(?i:in|inside|within|at)\s+(?:[Tt]he\s+)?$", wish[:one.start + len(re.match(r"(?:[Tt]he\s+)?", wish[one.start:])[0])]) and re.match(r"(?:[Tt]he\s+)?[A-Z]", wish[one.start:])), None)):
            spans.append((begin, end, site.name))  # "A bard sings in the Stone Lion Inn": he was put into the village
            continue
        if not main.outside and not main.level and len(parts := in_which(wish, begin, end, those)) > 1:
            spans += parts  # "A bard sings in the inn, and a rat sits in the cellar"
            continue
        named = hit and not hit["out"] and any(hit["what"].lower().split()[-1] in one.words.lower().split() for one in those)
        if not (hit and hit["out"]) and not named and not main.level and (site := next((one for one in those if one is not main and not one.outside and re.search(rf"\b(?:in|inside|within|(?<!front )of)\s+(?:the|this|that)\s+(?:[\w'’-]+\s+)?{re.escape(one.words.split()[-1])}\b", wish[begin:end], re.I) and one.end < begin), None)):
            spans.append((begin, end, site.name))  # "In the deeper part of the cave a girl is tied to a post"
            continue
        if not hit and main.outside and not main.level and here != main.name and re.search(rf"\b(?:in|around|through|across|over|about)\s+the\s+{re.escape(main.name.split()[-1])}\b", wish[begin:end], re.I):
            spans.append((begin, end, main.name))  # "In the castle a king sits. Four villagers walk about in the village"
            continue
        if not hit and main.outside and here == main.name and INDOORS.search(wish, begin, end) and len(homes := [one for one in those if one.of.startswith(f"{main.name} > ") and HOUSES.search(one.words)]) == 1:
            spans.append((begin, end, homes[0].name))
            continue
        if not main.level and (site := next((one for one in those if one is not main and not one.outside and begin <= one.start < end and HOLDS.match(wish, one.end) and not main.of.startswith(f"{one.name} > ")), None)):
            spans += [(begin, site.end, here), (site.end, end, site.name)]
            continue
        if not hit and IN_FRONT.match(wish, begin) and (site := next((one for one in those if one.outside and one is not main and begin <= one.start < end), None)):
            spans.append((begin, end, site.name))  # "In front of the house lies the square, where a crier calls"
            continue
        if not hit and (yard := GARDEN.match(wish, begin)) and (site := next((one for one in those if one.outside and one is not main and one.start == yard.start("out")), None)):
            spans.append((begin, end, site.name))  # "The garden has a fountain." And then it goes on in the house
            continue
        if not main.level and (site := next((one for one in those if one is not main and one.of and STOREY.match(wish, begin) and STOREY.match(wish, begin).start("what") == one.start), None)):
            spans.append((begin, end, site.name))  # "The cold cellar below holds the oldest barrel, and a spider has made its nest there"
            continue
        if (waits := WAITS_OUT.search(wish, begin, end)) and not hit and (site := next((one for one in those if one.outside and one is not main and one.name.startswith("Outside ")), None)):
            cut = max((other.end() for other in re.finditer(r",\s+(?:and|but|while)\s+|;\s*", wish[begin:waits.start()])), default=0)  # "a guard sits inside, and two dogs wait outside"
            after = re.compile(r",\s+(?:and|but|while)\s+(?=(?:an?|the|\d+|two|three|four|five|six|some)\s)|;", re.I).search(wish, waits.end(), end)
            spans.append((begin + cut, after.start() if after else end, site.name))
        land = next((one for one in those if one.outside and not main.outside and main.of.startswith(f"{one.name} > ")), None)
        if land and not hit and here == main.name and begin >= main.end and not ANIMALS_LIVE.search(main.words) and (parts := in_or_out(wish, begin, end, main, land, spans)):
            spans += parts
            continue
        if THERE.match(wish, begin) and spans and spans[-1][1] == begin and spans[-1][2] != here and not main.level:
            spans.append((begin, end, spans[-1][2]))
            continue
        if hit and hit["out"]:
            here = next((one.name for one in those if one.outside), main.name)
        elif hit and (site := next((one for one in sorted(those, key=lambda one: CASTLE_ON_TOP.search(one.words) is not None) if not one.level and hit["what"].lower().split()[-1] in f"{one.words} {one.name}".lower().split()), None)):
            here = site.name
        level = LEVEL.search(wish, begin, end)
        stays = "" if "\n" in wish[max(0, begin - 1):begin + 1] else those[0 if level["up"] else 1].name if level and main.level else stays  # what is told after "Below:" lies there, too
        spans.append((begin, end, stays or here))
    return lambda at: next((name for a, b, name in spans if a <= at < b), "")


# what nobody does in a room: "a windmill on a green hill. A farmer leads his cow to the trough". In a barn or a stable they do
IN_THE_OPEN = re.compile(r"\b(?:carts?|wagons?|troughs?|chickens?|hens?|geese|ducks?|cows?|cattle|ox(?:en)?|sheep|goats?|pigs?|horses?|mules?|donkeys?|camels?|pon(?:y|ies)|hay ?stacks?|fields?|scarecrows?|(?:row ?|fishing ?)?boats?|rafts?|piers?|jett(?:y|ies)|beach|shore|waves|"
                         r"(?:sea)?gulls?|fish(?:es|ing)|garden|orchard|(?:court|back)?\s?yard|fences?|camp ?fires?|trees?|chop(?:s|ping)?\s+(?:fire ?)?wood|plough(?:s|ing)?|shepherds?(?:ess)?|in\s+the\s+(?:sun|rain|snow|grass|sand|water))\b", re.I)
NOT_REALLY = re.compile(r"\b(?:tells?|telling|stor(?:y|ies)|sings?|talks?|speaks?|dreams?|paintings?|pictures?|statues?|eats?|cooks?|roasts?|heads?|hides?|toy|about)\b", re.I)  # "tells of a boat", "roasts a pig"
ANIMALS_LIVE = re.compile(r"\b(?:barns?|stables?|farm ?houses?|kennels?|boat ?houses?|ships?)$", re.I)
SAME_ONE = re.compile(r"\s*(?:the|this)\s+(?P<who>(?:[\w-]+\s+)??[\w-]+)(?=\s)", re.I)


def in_or_out(wish, begin, end, main, land, spans):
    """[(start, end, name)] of a sentence about a building and the land where it stands: who leads a cow to the trough does it outside, and who sleeps in the bed inside. [] if all of it is inside"""
    cuts, out = [begin, *(cut.start() for cut in CLAUSES.finditer(wish, begin, end)), end], []
    for start, stop in zip(cuts, cuts[1:]):
        words, who = wish[start:stop], SAME_ONE.match(wish, start, stop)
        before = next((name for a, b, name in reversed(spans) if who and re.search(rf"\b{re.escape(who['who'])}\b", wish[a:b], re.I)), "")
        out.append((start, stop, land.name if IN_THE_OPEN.search(words) and not NOT_REALLY.search(words) and not INDOORS.search(words) else before or main.name))
    return out if any(name == land.name for *_, name in out) else []


def in_which(wish, begin, end, those):
    """[(start, end, name)] of a sentence whose clauses tell of different places, each by its name, or []"""
    cuts = [begin, *(cut.start() for cut in CLAUSES.finditer(wish, begin, end)), end]
    out = []
    for start, stop in zip(cuts, cuts[1:]):
        site = next((one for one in those if not one.outside and one.end <= begin and re.search(rf"\b(?:in|inside|within)\s+(?:the|this|that)\s+(?:[\w'’-]+\s+)?{re.escape(one.words.split()[-1])}\b", wish[start:stop], re.I)), None)
        if not site:
            return []
        out.append((start, stop, site.name))
    return out if len({name for *_, name in out}) > 1 else []


SIDE_FIRST = re.compile(r"^(?P<side>(?:in|along|to|on|at)\s+the\s+[\w-]+(?:\s+(?:side|edge|end|shore|border|half|part|corner))?)\s*,?\s+(?:there\s+)?(?:(?:is|are|lies?|runs?|flows?)\s+)?(?P<what>.+)$", re.I)  # "In the north lies a forest": a forest in the north


def surrounds(wish, site, some):
    """The Demand for the city or the hill where a house stands: that is no room of it, and nobody builds it when the house is all that is wanted"""
    if site.outside or site.of:
        return None
    way = lambda one: re.sub(rf"\b{demands.FIRST}\s*$", "", wish[site.end:one.start], flags=re.I).rstrip() + " "
    return next((one for one in some if one.kind == "area" and one.start >= site.end and AROUND.fullmatch(way(one)) and is_open(one.words)), None)


UPON = re.compile(r"\s+(?:up)?on\s+an?\s+(?:[\w-]+\s+){0,2}?(?:pedestals?|plinths?)\b", re.I)


def told(wish, site, mine):
    """What is in a place, for its call: the rooms with what they shall have, or what stands under the open sky"""
    mine = sorted(mine, key=lambda one: (one.start, -one.end))
    wet = [] if site.outside else flooding.said(wish)  # "a cellar with knee-deep water" has a wet floor, and no lake among its rooms
    mine = [one for one in mine if not TRACKS.search(wish[:one.end]) and not (one.kind == "area" and any(water.start <= one.start and one.end <= water.end for water in wet))]
    comes = next((hit for hit in FROM.finditer(wish) if site.outside and hit.end() == site.start), None)  # the way down is a door of this place, see call
    those = [one for one in mine if not (comes and comes.start("by") <= one.start < comes.end()) and (one.kind in ("room", "area") or site.outside and one.kind == "thing" and re.search(r"\b(?:fountain|well)$", one.words, re.I)) and not re.match(r"where\b|one(?:\s+of\b|$)", one.words) and one.many and not (one.start < site.end and site.start < one.end) and not re.search(r"\b(?:interior|inside)\b", one.words, re.I)]
    those = [one for one in those if not (site.outside and A_CAMP.search(site.words) and ON_LEGS.search(one.words))]
    out, known, upto = [], [site.words], -1
    for one in those:
        if any(is_same(one.words, other) for other in known) or one.start < upto:
            continue
        known.append(one.words)
        end, words = one.end, one.words
        if (size := measures.behind(wish, end))[0]:
            words, end = words + size[0], size[1]
        if not site.outside and one.kind == "room" and (side := side_of(wish, one)):  # "On the left is a chamber with nets": the plan puts it there
            words, end = f"{words} on the {side[0].lower()}", max(end, side[2])
        if (lives := roomsense.WHERE_THEY.match(wish, end)) and not site.outside:  # "the small room where the teacher sleeps": what it is for tells what stands in it
            whose = re.sub(r"^(?:the|an?|his|her|their|its)\s+", "", (lives["who"] or "").strip(), flags=re.I)
            words, end = " ".join(filter(None, (re.sub(r"\s*\w+$", "", words), whose and f"{whose}{"'" if whose.endswith("s") else "'s"}", "bedroom"))), lives.end()
            known.append(words)
        elif (flows := flowing(wish, end))[0]:
            words, end = words + flows[0], flows[1]
        elif (more := WITH.match(wish, end)) and not any(other.kind == "person" and end < other.start < more.end() for other in mine):
            words, end = words + re.sub(r"^\s+(?:upstairs|downstairs|next door|nearby)\b", "", more[0]), more.end()
            words = re.sub(rf"\s+with\s+(?:an?|one)\s+{ON_LEGS.pattern}", "", words, flags=re.I) if site.outside and A_CAMP.search(site.words) else words
            while not site.outside and (also := next((other for other in mine if other.kind == "thing" and other.many and not other.about and re.fullmatch(r"\s*(?:,|,?\s*and)\s*", wish[end:other.start])), None)):  # "with a blackboard, three rows of desks and a globe": all of it stands there from the beginning
                words, end = f"{words} and {also.words}", also.end
                if up := UPON.match(wish, end):  # "a pearl on a pedestal" is one thing
                    words, end = words + up[0], up.end()
        elif not site.outside and out and (more := roomsense.BEHIND_IT.match(wish, end)):
            words, end = f"{words} behind it", more.end()
        elif not site.outside and (more := BESIDE.match(wish, end)):
            words += " beside it"
        elif site.outside and (more := re.match(r"\s+around\s+[\w -]+?(?:\s+with\s+[\w -]+)?(?=[,.;:]|$)", wish[end:])):
            words, end = words + more[0], end + more.end()
        if not site.outside and out and not words.endswith("behind it") and re.search(r"\b(?:behind|beyond) (?:it|that)\s+(?:(?:is|lies|there is)\s+)?$", wish[:one.start], re.I):  # "and behind it the small room"
            words += " behind it"
        upto, words = end, SIDE_FIRST.sub(lambda hit: f"{hit['what']} {hit['side'].lower()}", words.strip())
        known += [other.words for other in those if one.start < other.start < end]
        words = re.sub(r"^the\s+(?=(?:[\w-]+\s+)?(?:mountains|hills|woods)$)", "", words, flags=re.I)
        out.append(re.sub(r"^(?:the|his|her|its|their)\s+", lambda hit: "an " if words[hit.end():hit.end() + 1].lower() in "aeiou" else "a ", re.sub(r"^one\s+", "a ", words, flags=re.I), flags=re.I))
        out += emptied.told(wish, mine, one)
    return ", ".join(out)


def side_of(wish, one):
    """Where the wish says that a room lies as one comes in -> ("left", start, end of these letters), or None"""
    before, behind = re.search(r"(?:^|[.;,!?\n]|\band\b)\s*(?:and\s+)?(?P<all>(?:on|to)\s+(?:the|its|your)\s+(?P<side>left|right)(?:\s+(?:hand\s+)?side)?)\s*,?\s+(?:(?:there\s+)?(?:is|are|lies?|opens?)\s+)?$", wish[:one.start], re.I), None
    if not before:
        behind = re.match(r"\s+(?P<all>(?:on|to)\s+(?:the|its|your)\s+(?P<side>left|right)(?:\s+(?:hand\s+)?side)?)\b(?!\s+(?:of|is|are|lies?|stands?|sits?)\b)", wish[one.end:], re.I)
    hit, at = before or behind, 0 if before else one.end
    return hit and (hit["side"], at + hit.start("all"), at + hit.end("all"))


OF_THE_LAND = re.compile(r"\s+(?:mountains?|peaks?|highlands?|hills?|forests?|woods?|swamps?|moors?|valley|village|town|city|fields?|coast|shore|sea)\b", re.I)  # "in the snowy mountains" says nothing of the library inside


OF_PEOPLE = "furnish", "make_person", "make_thing"  # a wedding is no light, and is where its church is, see occasions.py


def is_mood(one, outside):
    """Whether new_area can make this mood. A sound that it doesn't know, "gulls cry", is one of make_sound's, and with nothing else among the mood the whole place was refused"""
    if not one.how.startswith("make_sound"):
        return not one.how.startswith(OF_PEOPLE)
    try:
        return bool(moods.mood(one.words, outside))
    except ValueError:
        return False


def chambers(wish, site, mine):
    """How many chambers a cave needs, if nobody says: one where one comes in, one for each group that lives there, and one at the end"""
    if not re.search(r"\b(?:caves?|caverns?|mines?|crypts?|tombs?|dungeons?|sewers?|catacombs?|lairs?|dens?|tunnels?)\b", site.words, re.I) or any(one.kind in ("room", "area") and re.search(r"\b(?:chambers|rooms|caves)(?:\s+in\s+a\s+\w+)?$", one.words) for one in mine) or sum(one.kind == "room" and one.many == 1 for one in mine) > 1:  # "a tasting room, a larder and a prison" are its rooms
        return ""
    groups = sum(demands.number(hit[0], "x") // 2 for one in mine if one.kind == "person" and (hit := re.match(rf"{demands.NUMBER.pattern}\s+(?:groups|bands|packs|gangs)", one.words, re.I)))
    return f"{('four', 'five', 'six', 'seven', 'eight')[min(groups, 4)]} chambers" if groups or site.level != 1 and sum(one.kind in ("person", "thing") for one in mine) > 5 else ""


def is_same(words, before):
    """Whether these words speak of the room that was named before: "the guard room" of "a guard room", but not "a throne room", though both are rooms. "The old library" is the library"""
    one, other = (roomsense.marks(roomsense.name_in(said)) or {naming_of(said)} for said in (words, before))
    return one == other or bool(re.match(r"(?:the|his|her|their|its)\s", words, re.I)) and (one < other or other < one)


def naming_of(words):
    return re.sub(r"(?:ies|y)$", "y", re.sub(r"(?<!s)s$", "", re.split(r"\s+(?:of|with|along|in|to|on|at|from|across)\s+", re.sub(r"^(?:in|along|to|on|at)\s+the\s+\S+\s+(?:lies?|runs?|flows?|is|are|there)?", "", words.lower()))[0].split()[-1])) if words.split() else ""


def is_its_rooms(words, has):
    """Whether a house is all told by the rooms that were named: "a schoolhouse: one classroom, and behind it a bedroom" has no third room that is the school. "A hospital with a kitchen" still needs its ward"""
    return any(re.search(rf"\b(?:{house})$", re.split(r"\s+(?:of|in|on|at|by|near)\s", words)[0], re.I) and re.search(rf"\b(?:{main})\b", has, re.I) for house, main in MAIN)


GROUNDS = {"path": r"(?:foot ?)?paths?|trails?", "road": r"roads?|roadside|wayside|streets?|lanes?", "pond": r"ponds?", "lake": r"lakes?", "stream": r"streams?|brooks?|creeks?", "river": r"rivers?", "gate": r"(?:(?:city|town|village) )?gates?"}
WALLED = re.compile(r"\b(?:city|town|village|hamlet|settlement)\b", re.I)  # who guards "the gate" of one means that of the place. A garden or a castle has one of its own
OF_ONE_KIND = (r"\b(?:paths?|trails?|roads?|roadside|wayside|streets?|lanes?|crossroads?)\b", r"\b(?:ponds?|lakes?|streams?|brooks?|creeks?|rivers?|water|seas?|oceans?|coasts?|shores?|beach(?:es)?|harbou?rs?|ports?|docks?|quays?|piers?|swamps?|marsh(?:es)?|oas[ie]s|islands?|canals?|waterfalls?)\b", r"\bgates?\b")
BY_THE = re.compile(rf"\b(?:blocks?|blocking|bars|by|at|beside|near|next to|along|on|in|into|down|up|across|over|around|behind|before)\s+the\s+(?:(?:very\s+)?(?:edge|side|bank|shore|middle)s?\s+of\s+the\s+)?(?:(?!(?:and|or|of)\b)[\w'’-]+\s+)?(?:{'|'.join(f'(?P<{word}>{said})' for word, said in GROUNDS.items())})(?![\w'’-]|\s+(?:house|bed|barrel|mill|wheel|gate|sign|lamp|inn|bridge)s?\b)", re.I)


def in_passing(wish, site, where, those=()):
    """[(what, start, end)] of the ground of a place that is only named because something is there: "two wolves wait by the path". Somebody has to lay that path. where: see belongs"""
    out = []
    front = "|".join(re.escape(one.words.split()[-1]) for one in those if not one.outside and one.of.startswith(f"{site.name} > "))
    its = lambda at: where(at) == site.name or front and re.search(rf"\b(?:in|inside|of|to|from)\s+(?:the|an?|his|her|their)\s+(?:[\w'’-]+\s+)?(?:{front})\s+$", wish[:at], re.I)  # "lives in the hut by the pond": she is inside, and the pond isn't
    for hit in BY_THE.finditer(wish) if site.outside else ():
        what = next(word for word, said in hit.groupdict().items() if said)
        kind = next(kind for kind in OF_ONE_KIND if re.search(kind, what))
        begin = clause_from(wish, hit.start())
        if what == "gate" and not WALLED.search(f"{site.words} {site.name}"):
            continue
        if re.search(r"(?:street|lane)s?$", hit[0], re.I) and not re.search(r"\b(?:villages?|hamlets?)\b", f"{site.words} {site.name}", re.I):  # all of a city is street, and a village has one only if somebody lays it
            continue
        if its(hit.start()) and not SAID_OF.search(wish[begin:hit.start()]) and not any(re.search(kind, one[0]) for one in out) and not re.search(kind, f"{site.words} {site.name}", re.I):
            out.append((what, hit.start(), hit.end()))
    return out


IN_A_ROOM = re.compile(rf"\b(?:in|into|from|inside|through|out of|across)\s+(?:the|an?|his|her|their|its)\s+(?P<room>(?:(?:old|dark|small|large|great|little|empty)\s+)?{rooms.KINDS.pattern})", re.I)


BEHIND_ITS_DOOR = re.compile(r"\b(?:behind|beyond|from|near|under|below)\s+(?:the|an?)\s+(?P<room>(?:(?:old|dark|locked)\s+)?(?:cellar|basement|attic|kitchen|pantry|crypt|library|ballroom|bedroom|study|nursery|chapel|storeroom|dungeon|vault))(?:\s+door)?\b", re.I)


def where_they_are(site, mine, parts):
    """The rooms that are named only by what somebody does in them: of "a manor, a cook sweeps in the kitchen" a manor without a kitchen was built"""
    said, out = f"{site.words}, {', '.join(parts)}".lower(), []
    for hit in (hit for one in mine if one.kind in ("doing", "mood") for hit in (IN_A_ROOM if one.kind == "doing" else BEHIND_ITS_DOOR).finditer(one.words)):  # "something scratches behind the cellar door"
        noun = hit["room"].lower()
        kind = interiors.recipe_of(noun)
        if kind and not any(noun in part or interiors.recipe_of(part) is kind for part in [*said.split(", "), *out]):
            out.append(f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}")
    return out


OASIS = re.compile(r"\boas[ie]s\b", re.I)
OF_AN_OASIS = re.compile(r"(?:(?:an?|the|some|its|two|three|four|several|many)\s+)?(?:(?:small|little|clear|cool|green|tall|blue|shady|deep|quiet)\s+)*(?:(?:date\s+)?palm(?:\s*trees?|s)?|trees|pools?|ponds?|springs?|water|water\s?holes?)", re.I)


def at_the_oasis(demand, files, areas):
    """demands.CHECKS: the palms and the pool of an oasis are a part of its ground, and no things"""
    if demand.kind not in ("thing", "area", "land") or demand.about or not OF_AN_OASIS.fullmatch(demand.words) or not any(demands.meant("oasis", files, [area]) for area in areas if f"{area}.git" in files):
        return None
    return demands.THERE, ""


OF_HOUSES = re.compile(r"\b(?:village|hamlet|settlement|town)\b", re.I)


def with_article(words):
    """"The old library" is an old library, and "two halls" are no "a two halls". But "30 m long hall" is one hall"""
    bare = re.sub(r"^(?:the|an?)\s+", "", words, flags=re.I)
    return bare[:1].lower() + bare[1:] if re.match(rf"(?:{demands.NUMBER.pattern})\s(?!(?:m|met(?:er|re)s?|ft|feet|foot|by|x)\b)", bare, re.I) else re.match(r"(?:an?\s+)?", words, re.I)[0].lower() + bare if re.match(r"an?\s", words, re.I) else f"{'an' if bare[:1].lower() in 'aeiou' else 'a'} {bare}"


def call(wish, site, mine, doors=(), ground=()):
    """The whole call for a place. doors: what in it leads to the other ones. ground: see in_passing"""
    has = told(wish, site, mine)
    stairs = [door.lower() for door in doors if "stairs" in door.lower()]
    if not site.outside:
        many = chambers(wish, site, mine)
        has = ", ".join(filter(None, (many, has, "an exit" if stairs and site.of and site.level < 2 else "", *stairs)))
    else:
        has = ", ".join(filter(None, (has, *(f"{'an' if door[:1] in 'aeiou' else 'a'} {door}" for door in doors if door not in has.lower()))))  # the way into what lies behind it
    what = "" if not site.outside and is_its_rooms(site.words, has) else "" if site.outside and has and site.words.lower().split()[-1] not in ("sea", "lake", "river", "ocean", "water") and not site.lone and not DRAWN.search(site.words) else with_article(site.words)
    if site.of and not site.level and not has:
        what = "a storage room" if re.search(r"\bcellar$", site.words, re.I) else "a courtroom" if re.search(r"\bcourt ?room$", site.words, re.I) else site.words if re.search(r"(?:rooms|chambers|cells|dormitories)$", site.words, re.I) and re.match(r"(?:two|three|four|five|six|seven|eight|nine|ten|twelve|\d+)\s", site.words, re.I) else ""  # "upstairs are four small bedrooms". What usually lies behind such a door is more than its name says, but a cellar became an infirmary and a laboratory
    if what:  # "a hall 20 m long"
        what += measures.behind(wish, site.end)[0]
    parts = [part for part in (what, has) if part]
    if CASTLE_ON_TOP.search(site.words):  # the door into the castle is the castle's, and no house of the village
        parts = [site.words, *filter(None, (", ".join(part for part in has.split(", ") if not re.fullmatch(r"an? (?:house|castle|village|hill)", part)),))]
    if site.own and site.outside and site.words.lower() not in ", ".join(parts).lower():  # its own name doesn't say what it is
        parts = [site.words, *parts]
    if site.outside and not site.of and re.search(r"\bhill$", site.words, re.I) and not re.search(r"\bhill\b", ", ".join(parts), re.I):
        parts = [site.words[:1].lower() + site.words[1:], *parts]  # the house is no longer all that it has
    if site.outside and not site.of and doors and (land := ITS_LAND.match(f" in {site.words if re.match(r'an?[ ]', site.words, re.I) else f'the {site.words}'}")) and not re.search(rf"\b{land['noun']}\b", ", ".join(parts), re.I):
        parts = [site.words[:1].lower() + site.words[1:], *parts]  # "a forest" with the inn in it
    if site.of.endswith("> church") and not re.search(r"\b(?:church|cathedral|chapel|temple|shrine)$", site.words, re.I):  # a monastery has more than the church that stands for it outside
        parts = [site.words[:1].lower() + site.words[1:], *(part for part in parts if part.lower() != site.words.lower())]
    if site.outside and not site.of and doors and any(hit["foot"] for hit in ON_A_HILL.finditer(wish)):
        parts = [", ".join(f"{part} at its foot" if part in [f"{'an' if door[:1] in 'aeiou' else 'a'} {door}" for door in doors] else part for part in ", ".join(parts).split(", "))]
    if hill := site.outside and next((hit for at in (site.end, *site.lone[1:], *([past_all(wish, site.end)] if A_CAMP.search(site.words) else ())) if (hit := ON_A_HILL.match(wish, at))), None):  # "a village at the foot of a hill" was the hill alone
        its = wish[slice(*site.lone)] if site.lone else site.words if SMALL_LAND.search(site.words) else ""
        if A_CAMP.search(site.words):  # said in one piece, for that is how the furniture knows on which level it comes
            parts = [f"{site.words} {'at the foot of' if hill['foot'] else 'on'} {hill['hill']}", *(part for part in parts if part.lower() != site.words.lower() and not part.lower().startswith(hill["hill"].lower()))]
        parts = [part.replace(its, "").strip(" ,") for part in parts] if its else parts
        parts = [*dict.fromkeys(re.sub(r"(?:,\s*)+", ", ", part) for part in parts if part), *([its + " at its foot" * bool(hill["foot"])] if its else [])]
    if site.outside and not site.of and OF_HOUSES.search(site.words) and not OF_HOUSES.search(", ".join(parts)):
        parts = [re.sub(r"^the\s+(?!.*\b(?:green|square))", "a ", site.words[:1].lower() + site.words[1:]), *parts]  # "a village with an inn" was clearings with one inn, and "a village with a pond" had no house
    if site.outside and not hill and A_CAMP.search(site.words) and not any(re.search(r"camp", part, re.I) for part in parts):  # "a forest" alone has no fire and no bedrolls
        parts = [f"{'an' if (bare := re.sub(r'^(?:the|an?)[ ]', '', site.words.lower()))[:1] in 'aeiou' else 'a'} {bare}", *parts]
    parts += [f"a {word}" for word in ground if not any(re.search(kind, word) and re.search(kind, ", ".join(parts), re.I) for kind in OF_ONE_KIND)]
    parts += [] if site.outside else where_they_are(site, mine, parts)
    if site.outside and OASIS.search(site.words) and not OASIS.search(", ".join(parts)):  # the desert has one ready, with its palms and its water
        parts = ["an oasis", *(part for part in ", ".join(parts).split(", ") if not OF_AN_OASIS.fullmatch(part))]
    side = 0
    light = ", ".join(dict.fromkeys(re.sub(r"^(?:to\s+)?(?:hear|listen to)\s+", "", one.words, flags=re.I) for one in mine if one.kind == "mood" and is_mood(one, site.outside) and not (site.of and not site.outside and OF_THE_LAND.match(wish, one.start + len(one.words))) and "darker" not in one.words and not re.fullmatch(r"(?:laugh|clap|cheer|applaud|giggle)s?|(?:bubbl|hammer|sing|chant)ing", one.words, re.I)))
    roof = insides.under_roof(site.name, site.name, "") if "> stairs" in site.of.lower() and not site.level and insides.ROOF.search(site.name) else ""  # up from a cave one comes into a barn, and into no other cave
    if site.of and not site.outside and not roof and site.of.split(" > ")[1].lower() in ("house", "cave") and insides.said_last(site.words) and (own := insides.fitting(site.name, site.words, "")) and insides.roofed(own[0]):
        door = insides.choices(site.of.split(" > ")[1])
        roof = "" if own[0] in {one[0] for one in door} else own[0]  # a chapel behind the door of a house is no living room
    if site.of.endswith("> church") and not roof and (own := insides.fitting(site.name, site.words, "")) and insides.roofed(own[0]):
        roof = own[0]
    wild = land_of(wish, site) if site.outside and not site.of else ""
    if site.lone and not wild and (not (there := insides.fitting(site.name, ", ".join(parts), "")) or insides.roofed(there[0])):  # "an inn at a crossroads" was made as the inside of one
        wild = insides.fitting(site.name, site.words, "")[0]
    if site.outside and not site.of and CASTLE_ON_TOP.search(site.words) or site.outside and not site.of and re.search(r"\bhill$", site.words, re.I) and (doors and "tower" in doors or any(A_CASTLE.search(part.strip()) for part in ", ".join(parts).split(","))):  # these have a castle on a rock, and a tower that one can enter
        wild = "trs02" if re.search(r"\b(?:snow\w*|winter\w*|icy|frozen)\b", wish, re.I) else "trm02"
    if site.outside and ships.spoken_of(wish):
        wild, parts = ships.FILE, ["a ship"]
    if site.of.endswith(ships.HULL):
        parts = [site.words]
    if site.of and re.search(r"\bruins?$", site.words, re.I):
        roof = "tdr01"  # there is one of the game's own for them
    if site.own and site.outside and re.search(rf"\b(?:{OF_HOUSE.pattern})$", site.words, re.I) and not re.search(r"\b(?:large|big|huge|great|wide|vast)\b", site.words, re.I):  # it was a wilderness of twelve tiles with hills
        side, parts = 5, [f"{site.words} with grass" if re.search(r"yard$", site.words, re.I) else site.words, *(part for part in parts if part.lower() != site.words.lower())]
    if site.outside and not site.of:
        parts = with_its_land(wish, site, parts, wild)
        light = light or "a swamp in the fog" * bool(re.search(rf"\b(?:{LAND_NEEDS[0][0]})\b", ", ".join(parts), re.I))  # by bright sunshine it was a wood with a lake
    given = {"name": site.name, "tileset": roof or wild, "rooms": re.sub(r"(?<=, )(?:An?|The)(?= [a-z])", lambda hit: hit[0].lower(), signs.bare(", ".join(parts), wish)), "mood": light, "width": side, "height": side, "inside_of": behind(site.of)}
    return f"new_area({', '.join(f'{key}={value if key in ("width", "height") else quoted(value)}' for key, value in given.items() if value)})"


def land_of(wish, site):
    """The tileset of the land in which a place lies, if its own words tell of another one or of none: "an excavation in the jungle", "a lumber camp at the edge of a wood", or "" """
    if fort := in_the_land(wish, site.words, site.end):
        return fort
    lies = AROUND.match(wish, RESTS.match(wish, site.end).end())
    land = lies and re.match(r"(?:the|an?|some)\s+(?:[\w'’-]+\s+){0,2}?" + insides.SKY.pattern, wish[lies.end():], re.I)
    if not land or not (there := insides.fitting(titled(land[0]), "", "")) or insides.roofed(there[0]):
        return ""
    if there[0] == "ttf01" and insides.NOT_IN_WOODS.search(site.words):
        return "tts01" if re.search(r"\b(?:snow\w*|winter\w*|icy|frozen)\b", wish, re.I) else ""
    if there[0] == "ttf01" and re.search(r"\b(?:lakes?|ponds?|sea|pools?|rivers?|streams?|brooks?)$", site.words, re.I):
        return ""  # the Forest has a pit instead of water and no stream, and the open country has trees as well
    if there[0] == "ttf01" and re.search(r"\b(?:snow\w*|winter\w*|icy|frozen)\b", wish, re.I):
        return "tts01"  # a wood in the snow
    own = insides.fitting(site.name, site.words, "")
    return there[0] if not own or there[0] not in ("ttr01", "tcn01") and own[0] in ("ttr01", "tcn01") else ""


def lies_aside(words, side, files, areas):
    """Whether the room of these words lies on that side of whoever comes in. None if nobody knows which one it is"""
    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
    plan.drv.rooms = (getattr(bench.open_now(), "rooms", None) if hasattr(bench, "open_now") else None) or {}
    asked, plain, seen = roomsense.marks(roomsense.name_in(words)), roomsense.PLAIN.search(words), []
    for area in areas:
        if f"{area}.are" not in files or f"{area}.git" not in files or not plan.tileset(area).interior or not (every := plan.as_told(area)):
            continue
        names = getattr(every, "names", {})
        those = [n for n, name in names.items() if (asked <= roomsense.marks(name) if asked else plain and name in (one := roomsense.single(plain[0].lower()), f"{side} {one}"))]
        first = every.get(1, ())
        doors = [(float(one["X"]) / terrain.TILE, float(one["Y"]) / terrain.TILE) for one in demands.opened(files[f"{area}.git"]).get("Door List") or ()] if len(first) > 1 else []
        others = [tile for tiles in every.values() if len(tiles) > 1 for tile in tiles]
        middle = [sum(v) / len(others) for v in zip(*others)] if others else [0, 0]
        near = [door for door in doors if min(math.dist(door, (x + 0.5, y + 0.5)) for x, y in first) < 1.2]
        start = max(near, key=lambda door: math.dist(door, middle)) if near else tuple(sum(v) / len(first) + 0.5 for v in zip(*first)) if first else None
        seen += [leftright.room_side(every, start, n) for n in those] if start else []
    return None if not seen else (demands.THERE, "") if side in seen else (demands.WRONG, f"it lies {'straight ahead' if 'middle' in seen else f'on the {seen[0]}' if seen[0] else 'nowhere beside the others'}")


def quoted(words):
    return '"' + " ".join(words.replace("\\", "").replace('"', "'").split()) + '"'


def checks(demand, files, areas):
    """demands.CHECKS: whether there is a place of this name"""
    if demand.kind == "way" and (hides := re.fullmatch(r"behind\s+(\w+?)(?:es|s)?", demand.words, re.I)):
        for area in areas:
            root = demands.opened(files[f"{area}.git"]) if f"{area}.git" in files else {}
            doors = [(float(one["X"]), float(one["Y"])) for one in root.get("Door List") or () if re.search("secret|hidden", str(one.get("Tag", "")), re.I)]
            things = [(float(one["X"]), float(one["Y"])) for one in root.get("Placeable List") or () if re.search(hides[1][:5], f"{creatures.called(one)} {one.get('TemplateResRef', '')}", re.I)]
            if any(math.dist(door, thing) <= 5 for door in doors for thing in things):
                return demands.THERE, ""
        return demands.MISSING, "nothing stands before that door"
    if demand.kind == "way" and "link_areas(" in demand.how:
        return are_linked(re.findall(r'\b(?:to_)?area="([^"]*)"', demand.how), files)
    if demand.kind == "way" and (home := re.search(rf'name="{re.escape(demand.place)}"[^\n]*?inside_of="([^">]*?) > ', demand.how)) and re.search(r"\b(?:leads?|goes|opens)\b", demand.words, re.I):
        return are_linked((demand.place, home[1]), files)
    if demand.kind == "way" and BELOW_IT.fullmatch(demand.words):
        return leads_there(files, areas)
    if demand.kind == "looks" and (side := roomsense.ON_A_SIDE.fullmatch(demand.words)) and (rooms.KINDS.search(demand.about) or re.search(rf"\b{roomsense.ANY}\b", demand.about, re.I)):
        return lies_aside(demand.about, side["side"].lower(), files, areas)
    if demand.kind == "looks" and re.fullmatch("foot|bottom|base|top", demand.words, re.I) and demand.about:
        return by_the_hill(files, areas, demand.words.lower() == "top", bool(A_CAMP.search(demand.about)))
    if demand.kind == "land":
        return lies_there(demand.words, files, areas)
    if demand.kind != "area" or not demand.place or not FLOOR.fullmatch(demand.words) and titled(demand.words) not in demand.place and demand.place.lower() not in demand.words.lower():
        return None
    names = [colortext.title(demands.opened(files[f"{area}.are"])["Name"]).lower() for area in areas if f"{area}.are" in files]
    if not any(demand.place.lower() in name for name in names):
        return demands.MISSING, "no area has this name"
    if demand.many and re.search(r"\bhills?$", demand.words, re.I) and not a_hill(files, areas):  # its name alone makes none
        return demands.WRONG, "the ground is flat there", True
    if demand.many and re.search(r"\bgate(?:$|\s+of\b)", demand.words, re.I) and not a_gate(files, areas):
        return demands.WRONG, "no gate stands there", True, 'place(area="AREA", things=[{"kind": "building", "what": "gate"}])'
    return demands.THERE, ""


def road_to(wish, site, how):
    """The way to a place under the open sky as a demand of its own: once both lands stood, nobody missed the road between them"""
    leads = max(WAY_BY.finditer(wish, 0, site.start), key=lambda hit: hit.start(), default=None)
    if leads and not re.search(r"[.;!?\n]", wish[leads.end():site.start]):
        return Demand(leads[0], "way", start=leads.start(), place=site.name, how=how)
    noun = site.words.split()[-1]
    return Demand(noun, "way", start=site.start + wish[site.start:site.end].lower().index(noun.lower()), place=site.name, how=how)


def are_linked(names, files):
    """Whether one of these two areas leads to the other one, by a door or by a trigger. Both ends are looked for in all the files: a check is only told the areas of its own place"""
    areas = [name[:-4] for name in files if name.endswith(".are")]
    codes = {colortext.title(demands.opened(files[f"{area}.are"])["Name"]).lower(): area for area in areas if f"{area}.are" in files}
    both = [codes.get(name.lower(), "") for name in names]
    if len(both) < 2 or not all(f"{area}.git" in files for area in both):
        return demands.MISSING, "one of the two places isn't there yet"
    ways = [[one for key in ("Door List", "TriggerList") for one in demands.opened(files[f"{area}.git"]).get(key) or ()] for area in both]
    tags, goals = ([{str(one.get(field) or "").lower().removeprefix("wp_") for one in those} - {""} for those in ways] for field in ("Tag", "LinkedTo"))  # one arrives beside a trigger, at a waypoint
    return (demands.THERE, "") if goals[0] & tags[1] or goals[1] & tags[0] else (demands.MISSING, "no way leads from one to the other")


def leads_there(files, areas):
    """Whether a door or stairs of this place lead into another one: a crypt that lies under nothing has only the door at which players begin"""
    for area in (area for area in areas if f"{area}.git" in files):
        root = demands.opened(files[f"{area}.git"])
        ways = [one for key in ("Door List", "TriggerList") for one in root.get(key) or ()]
        own = {str(one.get("Tag") or "").lower() for one in ways}
        if any(goal and goal not in own for one in ways for goal in [str(one.get("LinkedTo") or "").lower()]):
            return demands.THERE, ""
    return demands.MISSING, "nothing lies above it, for no way leads there"


def by_the_hill(files, areas, up, camp=False):
    """Whether a house stands on a hill, or, if it isn't up, beside one and none on it. camp: the same for its fire, its tents and its beds"""
    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
    seen = False
    for area in (area for area in areas if f"{area}.are" in files and not plan.tileset(area).interior):
        corners = plan.land(area).corner
        usual = collections.Counter(high for _, high in corners.values()).most_common(1)[0][0]
        top = {spot for spot, (_, high) in corners.items() if high > usual}
        houses = [tuple(tile) for one in plan.standing(area) for tile in one["covers"]]
        if camp:
            rows = [one for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if re.search(r"camp ?fire|\btents?\b|bed ?rolls?", creatures.called(one), re.I)]
            houses = [(int(x // 10), int(y // 10)) for x, y in (demands.spot(one)[:2] for one in rows)]
        its = [[(x + i, y + j) in top for i in (0, 1) for j in (0, 1)] for x, y in houses]
        high = any(all(those) if camp else any(those) for those in its)  # a tent stands close to the cliff, on the tile that has it
        if high and not up:
            return demands.WRONG, f"{'the camp' if camp else 'a house'} stands on the hill"
        seen = seen or (high if up else bool(top and houses))
    return (demands.THERE, "") if seen else (demands.MISSING, f"no {'camp' if camp else 'house'} stands {'on' if up else 'beside'} a hill")


def a_hill(files, areas):
    """Whether the ground is higher somewhere. Inside of a building nobody can say it"""
    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
    outside = [area for area in areas if f"{area}.are" in files and not plan.tileset(area).interior]
    return not outside or any(high for area in outside for _, high in plan.land(area).corner.values())


def a_gate(files, areas):
    """Whether a gate stands in these areas, or something of ours that is called so. Inside of a building nobody can say it"""
    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
    outside = [area for area in areas if f"{area}.are" in files and not plan.tileset(area).interior]
    return not outside or bool(demands.meant("gate", files, outside))


def settles(wish, some):
    """demands.PLACED"""
    some = [one for one in some if one.kind != "thing" or not RAILS.fullmatch(one.words) or not any(other.kind == "area" and other.start == one.start for other in some)]  # new_area lays them, and there is no such thing
    some = [one for one in some if not (one.kind in ("area", "room") and WRITTEN.search(wish[:one.start]))]
    some = [one for one in some if not (one.kind == "area" and re.search(r"\b(?:sea|water|ocean|waves)$", one.words, re.I) and (FETCHED.search(wish[:one.start]) or re.match(r"\s+(?:is|are|can be) heard", wish[one.end:], re.I)))]
    if (event := event_of(wish)) and (part := next((one for one in some if one.kind in ("area", "room") and one.start == event.start), None)):  # "a village fair on the green": only the village was heard, and "green" was left over
        some = [one._replace(words=wish[event.start:event.end], kind="area") if one is part else one for one in some if one is part or not event.start <= one.start < event.end or one.kind == "mood" and "make_person(" in one.how]  # "A wedding on the village green" was an empty meadow
    painted = furniture.on_pictures(wish)  # "a painting of a ship" put a ship into the castle
    some = [one for one in some if not (one.kind in ("area", "room") and any(start <= one.start < end for start, end in painted))]
    if not (those := sites(wish, some)):
        return some
    for site in (one for one in those if one.own):  # "A cave called B with three goblins lies behind the tavern": the cave does, and not the goblins
        if by := THE_ROAD.search(wish[:site.start]) or LIES_BELOW.search(wish[:site.start]):  # the skeletons were called the Red Boar
            some = [one._replace(how=one.how.replace(wish[by.start():site.end], "")) if one.kind in ("person", "looks", "thing") else one for one in some]
        if (lies := LIES_BY.search(wish, site.end)) and not re.search(r"[.;!?\n]", wish[site.end:lies.start()]):
            some = [one._replace(how=one.how.replace(lies[0], "")) if one.kind in ("person", "looks", "thing") else one for one in some if not (one.kind == "doing" and lies.start() <= one.start < lies.end())]
    outs = []
    for house in (one for one in those if one.of and not one.outside and not one.level):  # the land where a house stands may be told after it: one is there by the door, and no road has to be laid
        for land in (one for one in those if one.outside and house.of.startswith(f"{one.name} > ") and house.start < one.start):
            if hit := THE_WAY_OUT.search(wish[:land.start]):
                some = [one for one in some if not hit.start("way") <= one.start < land.start]
                if by := THE_ROAD.search(wish[:land.start]):  # "a tavern with a cook and a road leads to a forest"
                    till = name.end() if (name := CALLED.match(wish, land.end)) else land.end
                    some = [one._replace(how=one.how.replace(wish[by.start():till], "")) if one.kind in ("person", "looks", "thing") else one for one in some]
                outs.append((hit, house))
    if those[0].lone:  # see seen_from_outside
        start, end = those[0].lone
        house = f'place(area="AREA", things=[{{"kind": "building", "what": "{furniture.one_of(wish[start:end].lower().split()[-1])}"}}])'
        some = [*(one for one in some if one.kind not in ("area", "room") or one.start >= end), Demand(wish[start:end], "room", start=start, how=house)]
    some = [one for one in some if not (one.kind == "person" and those[0].start <= one.start and one.end < those[0].end and (re.match(r"['’]s\s", wish[one.end:]) or ships.spoken_of(wish)))]  # in "a pirate ship's hold" no pirate is asked for
    land = surrounds(wish, those[0], some)
    some = [one._replace(kind="", how="", **({"state": demands.EYES} if demands.IN_A_TOWN.fullmatch(one.words) else {"why": demands.UNHEARD})) if one is land else one for one in some]
    place = belongs(wish, those)
    # A number is where in the wish somebody is found again: another place than the one where they are named first
    hill = ON_A_HILL.match(wish, those[1].end) if len(those) > 1 and those[0].outside and those[1].of.startswith(f"{those[0].name} > ") else None
    slope = {hill.start("hill"), hill.start("foot"), hill.start("top")} if hill else set()  # these are said of the land, and not of the house in it
    at = lambda one: those[0].name if one.start in slope else next((site.name for site in those if len(those) > 1 and not site.level and site.start == int(one.place)), "") or place(int(one.place)) if one.place.isdigit() else next((site.name for site in those if not site.level and site.start <= one.start < site.end and len(those) > 1), place(one.start))
    placed = [one._replace(place=at(one)) for one in some if one.kind in ("area", "mood") or one.kind == "room" and one.start == those[0].start and not any(other.kind == "area" and other.start == one.start for other in some) or one.kind == "looks" and CALLED.match(wish, one.start) or not any(site.start <= one.start and one.end <= site.end and site.start < site.end and not (one.kind == "person" and LIVES_IN.search(wish[site.start:one.start])) for site in those)]  # "a school" of "a school of magic". The name of an inn stands on its sign, too
    known = lambda one: any(other.kind == "room" and other.start < one.start and other.place == one.place and is_same(one.words, other.words) for other in placed) or any(site is not those[0] and site.start < one.start and is_same(one.words, site.words) for site in those)
    placed = [one for one in placed if not (one.kind == "room" and re.match(r"(?:the|his|her|their|its)\s", one.words, re.I) and known(one))]  # "in the library a ghost" after "a library"
    who = {one.words: one.place for one in placed if one.kind == "person" and one.place}
    placed = [one._replace(place=who[one.about]) if one.kind in ("looks", "doing", "talk", "quest") and one.about in who and one.place else one for one in placed]  # what somebody asks for is asked where they stand
    if yard := next((site for site in those if site.outside and any(other.of.startswith(f"{site.name} > ") and other.start < site.start for other in those)), None):  # the night and the rain are around the house, too
        low = next(other for other in those if other.of.startswith(f"{yard.name} > "))
        inner, dark = low.name, lambda one: DEEP.search(low.words) and low.start <= one.start < low.end  # "a dark cave under a village" is no dark village
        both = [one for one in placed if one.kind == "mood" and one.place in (inner, yard.name) and not dark(one) and not one.how.startswith(OF_PEOPLE)]
        placed = [one._replace(place=yard.name) if one.kind == "mood" and one.place == inner and not dark(one) and not one.how.startswith(OF_PEOPLE) and ("make_sound" not in one.how or WEATHER.search(one.words)) else one for one in placed]
    if those[0].outside and ships.spoken_of(wish):
        placed = ships.settled(wish, placed, those[0].name, those[1].name if len(those) > 1 else "")
    if those[0].level and named_floors(wish, those[0].name):  # who "sleeps on the second floor" sleeps in the area of that floor, and no floor has to be found in it
        placed = [one._replace(words=re.sub(rf"\s*{FLOOR.pattern}$", "", one.words, flags=re.I), how=re.sub(rf"\s*{FLOOR.pattern}", "", one.how, flags=re.I)) if one.kind in ("person", "doing", "thing") else one
                  for one in placed if one.kind not in ("doing", "thing") or not FLOOR.fullmatch(one.words)]
    if those[0].level:  # the evening and the mist are on each floor, whichever was named last
        placed = [one._replace(place="") if one.kind == "mood" and "make_sound" not in one.how and WEATHER.search(one.words) and re.match(r"\s*it(?:'s| is| was)\b", wish[max((begin for begin, _ in sentences(wish) if begin <= one.start), default=0):], re.I) else one for one in placed]
    whole = [one for one in placed if not one.place]
    out, ground = [], {site.name: in_passing(wish, site, place, those) for site in those} if not ships.spoken_of(wish) else {}
    linked = []
    for n, site in enumerate(those):
        mine = [one for one in placed if one.place == site.name] + (whole if site.level < 2 or not site.level else [one for one in whole if one.kind == "mood"]) + ([one for one in both if "make_sound" not in one.how] if yard and site.name == inner else [])
        how = call(wish, site, mine, [door for other in those for of, _, door in [other.of.partition(" > ")] if of == site.name], [word for word, *_ in ground.get(site.name, ())])
        if site.road:
            linked.append(road_to(wish, site, f'link_areas(area="{site.road}", tag="any side", to_area="{site.name}", to_tag="any side")'))
        have = next((k for k, one in enumerate(placed) if (one.kind == "area" and one.start < site.end and site.start < one.end if site.level < 2 else one.kind == "way" and LEVELS.search(one.words))), None)
        out.append((site, how, have))
    first = min(those, key=lambda site: (site.start, site.level))
    every = ", then ".join(how for _, how, _ in sorted(out, key=lambda one: bool(those[0].level) and not (one[0].outside and not one[0].of)))  # the land before a tower comes first, for from there one goes in
    levels = ", then ".join(how for site, how, _ in out if site.level > 1)
    for site, how, have in out:
        if site.of and "stairs" not in site.of.lower() and site.level < 2 and not site.of.endswith(ships.HULL):  # a land may have been made without such a house: then one is put there first
            home, inner = site.of.partition(" > ")[0], (insides.fitting(site.name, site.words, "") or [""])[0]
            other = how.replace(f'inside_of="{behind(site.of)}"', f'inside_of="{home} > any house"')
            other = other if "tileset=" in other or site.of.endswith("> house") or not insides.roofed(inner) else other.replace(f'name="{site.name}"', f'name="{site.name}", tileset="{inner}"', 1)
            how += f'\nplace(area="{home}", things=[{{"kind": "building", "what": "house"}}]), then {other}'
        how = "\n".join([every, *how.split("\n")[1:]]) if site is first and len(those) > 1 else how  # what it lies behind is said later, and has to be there before
        if site.level > 1:
            if have is not None:
                placed[have] = placed[have]._replace(how=levels)
        elif have is None and (hall := next((k for k, one in enumerate(placed) if one.kind == "room" and one.start == site.start), None)) is not None:  # the one room is the place
            placed[hall] = placed[hall]._replace(how=how, place=site.name)
            placed = [one._replace(how=how) if one.kind == "area" and not one.how else one for one in placed]
        elif have is not None:
            one = placed[have]
            words, start = (one.words, one.start) if one.start <= site.start else (wish[site.start:site.end], site.start)  # "a brewery inside a mountain", of which the mountain alone was heard
            placed[have] = one._replace(words=words, start=start, how=how, place=site.name)
        else:
            placed.append(Demand(wish[site.start:site.end], "area", start=site.start, place=site.name, how=how))
        if (hides := re.search(r"\bbehind\s+(?P<what>crates|barrels|boxes|rocks)\b", site.words, re.I)) and " > " in site.of:
            home = site.of.partition(" > ")[0]
            door = "_to_".join(re.sub(r"\W+", "", name.lower())[:14] for name in (home, site.name))
            placed = [one for one in placed if not (one.kind == "thing" and site.start <= one.start < site.end)]
            things = json.dumps([{"kind": "placeable", "what": code, "next_to": door} for code in HIDES[hides["what"].lower()]])
            placed.append(Demand(hides[0], "way", start=site.start + hides.start(), place=home, how=f'place(area="AREA", things={things})'))
    level_of = {site.level: site.name for site in those if site.level}
    placed += [Demand(wish[start:end], "area", start=start, place=level_of[level], how=every) for start, end, level in (named_floors(wish, those[0].name) if level_of else ()) if not any(one.start < end and start < one.end for one in placed)]
    placed += [Demand(wish[start:end], "land", start=start, place=site.name, how=how) for site, how, _ in out for _, start, end in ground.get(site.name, ()) if not any(one.start < end and start < one.end for one in placed if one.kind)]
    placed += in_which_land(wish, those, placed)
    placed += said_again(wish, those, placed)
    for site, how, _ in out:  # "under" was a word that nobody checked
        if site.of and not site.outside and not site.level and re.search(rf"\bstairs down$|> (?:{DEEP.pattern})$", site.of, re.I):
            begin, end = next((a, b) for a, b in sentences(wish) if a <= site.start < b)
            under = [hit for hit in re.finditer(rf"\b(?:{BELOW_IT.pattern})\b", wish[begin:end], re.I) if not (what := re.match(r"\s+(?=an?\s)", wish[begin + hit.end():])) or any(one.start == begin + hit.end() + what.end() for one in those)]
            said = min(under, key=lambda hit: min(abs(begin + hit.start() - site.end), abs(begin + hit.end() - site.start)), default=None)
            if said and not any(one.start < begin + said.end() and begin + said.start() < one.end for one in placed if one.kind):
                placed = [*(one for one in placed if one.start != begin + said.start()), Demand(said[0], "way", start=begin + said.start(), place=site.name, how=how)]
    placed += linked
    placed += [Demand(hit["way"], "way", start=hit.start("way"), place=house.name, how=next(how for site, how, _ in out if site is house)) for hit, house in outs]
    for site in those:  # "a tavern called A ... leads to a forest called B": the tavern was called Tavern
        placed = placed if site.level and site is not those[0] else by_its_name(wish, site, placed)
    return hung_at_once(fading(placed, those))


# What the ground needs so that it is this land
LAND_NEEDS = ((r"swamps?|swampland|marsh(?:es|land)?|bogs?|mires?|fens?", "a swamp", r"\b(?:swamp|marsh|bog|mire|fen)\w*\b"), (r"mountains|hills|highlands", "mountains", r"\b(?:mountains|hills?|cliffs?|rocks?)\b"),
              (r"forests?|woods|woodlands?", "a forest", r"\b(?:trees|forest|woods?)\b"),
              (r"seas?|oceans?|coasts?|shores?|beach(?:es)?", "a coast", r"\b(?:coasts?|seas?|oceans?|shores?|beach(?:es)?|water|harbou?rs?|ports?|docks?|piers?|quays?|lakes?)\b"))  # "a fishing village by the sea" had none


def with_its_land(wish, site, parts, wild=""):
    """The parts of a land under the open sky, with what its ground needs: "a path through a swamp" was a path in a meadow, and "a village with mountains behind it" had none, or nothing else"""
    way = THROUGH.search(site.words) if A_WAY.search(THROUGH.sub("", site.words)) else None
    beside = None if wild else BESIDE_MOUNTAINS.match(wish, site.end)  # a tileset that was chosen for its land has that already
    lies = None if wild else IN_LAND.match(wish, RESTS.match(wish, site.end).end())
    land = way[0] if way else beside["land"] if beside else lies["land"] if lies else site.words
    if way:
        noun = A_WAY.search(THROUGH.sub("", site.words))[0].lower()
        parts = [part for part in parts if not THROUGH.search(part)]
        parts = parts if any(A_WAY.search(part) or LAND_ROAD.search(part) for part in parts) else [f"a {noun}", *parts]
    if beside:
        parts = [site.words[:1].lower() + site.words[1:], *(part for part in parts if part.lower() not in ("mountains", "hills", site.words.lower()))]
    if not way and A_WAY.search(site.words) and not any(LAND_ROAD.search(part) for part in parts):  # "A road. An inn stands by the road" had an inn alone
        parts = [f"a {A_WAY.search(site.words)[0].lower()}", *parts]
    for said, needs, there in LAND_NEEDS:
        if re.search(rf"\b(?:{said})$", land) and not re.search(there, ", ".join(parts), re.I):  # (the village Lower Marsh lies in none)
            parts = [*parts, needs]
    return parts


LAND_ROAD = re.compile(r"\b(?:roads?|paths?|trails?|tracks?|streets?|cross ?roads)\b", re.I)
BESIDE_MOUNTAINS = re.compile(r"(?:\s+(?:that|which))?(?:\s+(?:lies|stands|nestles|is|sits))?\s+(?:(?:with|between|among|amid|below|under|near|by|at\s+the\s+(?:foot|feet|edge)\s+of)\s+(?:(?:the|some)\s+)?(?:(?:high|tall|snowy|great|steep|dark|green|rocky|low)\s+)*(?P<land>mountains|hills))\b(?:\s+(?:behind|around|beyond|near|beside|above|over)\s+(?:it|them)|\s+all\s+around)?", re.I)
# "at the edge of the desert": what the tileset or the ground of an area is called then
LIES_IN = {r"swamps?|marsh(?:es)?|bogs?": "water|swamp|marsh|bog", r"mountains|hills|highlands": "mountain|alpine", r"deserts?|dunes?|oasis": "desert", r"forests?|woods|woodlands?|groves?|jungle": "forest|tree|wood", r"lakes?|seas?|rivers?|streams?|ponds?|ocean|water|coasts?|shores?|beach": "water|sea|lake|river|stream", r"(?:foot ?)?paths?|trails?|roads?|roadside|wayside": "road|street|path|trail", r"tundra|glaciers?|snow": "snow|ice|winter|frozen"}
IN_LAND = re.compile(rf"(?:{AROUND.pattern})(?:(?:the|an?)\s+)?(?:(?:deep|dark|old|dense|great|wide|hot|frozen|small|big|large|quiet)\s+)*(?P<land>{'|'.join(LIES_IN)})(?![\w'’-]|\s+(?:village|town|inn|road|path|pass|camp)\b)", re.I)


SAID_AGAIN = re.compile(rf"\b(?:(?:leads?|winds?|runs?|goes|cuts?|snakes?)\s+(?:through|across)|beside|by|along|near)\s+the\s+(?:[\w-]+\s+)?(?P<land>{LAND_ROAD.pattern[2:-2]}|forest|woods|swamp|marsh|desert|mountains|hills)\b", re.I)


def said_again(wish, those, placed):
    """Demands for the ground that a later sentence names once more: "A swamp. A path leads through the swamp", "a path. A hut stands beside the path" """
    out = []
    for hit in SAID_AGAIN.finditer(wish):
        site = next((site for site in those if site.outside and site.start < hit.start() and re.search(rf"\b{hit['land']}\b", site.words, re.I)), None)
        if site and hit.start() >= site.end and not any(one.start < hit.end() and hit.start() < one.end for one in placed if one.kind):
            out.append(Demand(hit[0], "land", start=hit.start(), place=site.name, how=next((one.how for one in placed if one.place == site.name and one.how.startswith("new_area")), "")))
    return out


def in_which_land(wish, those, placed):
    """The Demand for the land where the first place lies, which nobody else has heard"""
    main = min(those, key=lambda site: (site.start, site.level))
    outside = main.outside and not main.of
    way = next((hit for hit in THROUGH.finditer(wish, main.start, main.end)), None) if outside and THROUGH.search(main.words) else None
    hit = way or outside and (BESIDE_MOUNTAINS.match(wish, main.end) or IN_LAND.match(wish, RESTS.match(wish, main.end).end())) or None
    if not hit and outside and CASTLE_ON_TOP.search(main.words) and (castle := re.compile(r"\b(?:at\s+the\s+foot\s+of|in\s+the\s+shadow\s+of)\s.*", re.I).search(wish, main.start, main.end)):
        how = next((one.how for one in placed if one.place == main.name and one.how.startswith("new_area")), "")
        return [Demand(castle[0], "land", start=castle.start(), place=main.name, how=how)]
    if not hit or any(one.start < hit.end() and (hit.start("land") if not way else hit.start()) < one.end for one in placed if one.kind and one.start != main.start and not (hit.re is BESIDE_MOUNTAINS or way) ):
        return []
    begin = hit.start() + len(re.match(r"\s*", hit[0])[0])
    how = next((one.how for one in placed if one.place == main.name and one.how.startswith("new_area")), "")
    return [Demand(wish[begin:hit.end()], "land", start=begin, place=main.name, how=how)]


def lies_there(words, files, areas):
    """Whether one of these areas lies in that land, by its tileset or by what is painted on its ground"""
    if re.search(r"\b(?:castle|fortress)\b", words, re.I):
        return (demands.THERE, "") if a_hill(files, areas) else (demands.MISSING, "the ground is flat there, and the castle stands on a hill")
    said = next(names for land, names in LIES_IN.items() if re.search(rf"\b(?:{land})\b", words, re.I))
    if said.startswith("mountain") and a_hill(files, areas):
        return demands.THERE, ""
    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
    for area in (area for area in areas if f"{area}.are" in files):
        tileset, land = plan.tileset(area), plan.land(area)
        ground = {*(corner for corner, _ in land.corner.values()), *land.edge.values(), *(("water",) if any(corner in terrain.wet(land.set) for corner, _ in land.corner.values()) else ())}
        if not tileset.interior and (re.search(said, f"{tileset.own_title} {tileset.name}", re.I) or any(re.search(said, str(name), re.I) for name in ground)):
            return demands.THERE, ""
    return demands.MISSING, "its ground tells nothing of that"


HIDES = {"crates": ("plc_box1",) * 3, "boxes": ("plc_box1",) * 3, "barrels": ("plc_barrel",) * 3, "rocks": ("plc_boulder", "nw_plc_rock1", "nw_plc_rock2")}  # what stands before a secret door. One boulder: three leave no way


def hung_at_once(placed):
    """What hangs behind a throne, and how many dead lie in a crypt, is asked for in the same call as its room. In a call of its own it found the banners of the room there, and hung to the side of them"""
    out = list(placed)
    for one in placed:
        call = re.match(r'furnish\(area="AREA", what="(?P<what>[^",]+)"\)', one.how) if one.kind == "thing" and not one.about else None
        asked = furniture.asked(call["what"]) if call else ()
        dead = len(asked) == 1 and asked[0].role in ("tomb", "coffin") and re.match(rf"(?:{demands.NUMBER.pattern})\s", call["what"], re.I) and not asked[0].where  # a crypt has rows of them, unless it hears with the first call how many
        at = len(asked) == 1 and asked[0].role in interiors.HANGING and re.fullmatch(r"(?:behind|above) (.+)", asked[0].where)
        if not at and not dead:
            continue
        before = [other.words for other in placed if other.kind in ("room", "area") and other.place == one.place and other.start < one.start]
        its = interiors.crypt if dead else interiors.recipe_of(interiors.kind_of([at[1]] * 9))  # behind a throne is in the throne room, whichever room was named last
        own = [re.sub(r"^the\b", "a", words.lower()) for words in before if its and interiors.recipe_of(words) is its] or (before if len(before) == 1 else [])
        what = re.sub(r"\s+hangs?\b", "", f"{call['what'][:1].lower()}{call['what'][1:]}")
        for n, other in enumerate(out):
            if other.place == one.place and (made := re.search(r'new_area\(name="[^"]*"[^)]*?rooms="([^"]*)"', other.how)):
                parts = made[1].split(", ")
                if (k := next((k for k, part in enumerate(parts) if part.lower() in own), 0 if own and len(parts) == 1 else None)) is not None and what not in parts[k]:
                    parts[k] += f" with {what}"
                    out[n] = other._replace(how=f'{other.how[:made.start(1)]}{", ".join(parts)}{other.how[made.end(1):]}')
    return out


def by_its_name(wish, main, placed):
    """The place that a wish begins with is called as the user calls it: "Port Elm, a harbor village" was made as "Harbor Village", and nobody found Port Elm in the module again"""
    green = next((hit for hit in GREEN.finditer(wish) if hit.start("what") == main.start), None)
    full = main.words + (re.match(r"(?:\s+(?:(?:of|the)\s+)*[A-Z][\w'’-]*)*", wish[main.end:]) or [""])[0]
    hit = OWN_NAME.search(wish[:main.start]) or CALLED.match(wish, main.end) or BY_NAME.match(main.words) or BY_NAME.match(full) or TOWN_OF.match(full) or HELD_THERE.search(main.words) and IN_TOWN.match(wish, main.end) or green
    said = signs.of(wish, main.start) or (hit["name"] if hit else "")
    name = re.sub(r"^the\s", "The ", " ".join(said.split()))[:MOST].strip()
    if not name or name == main.name:
        return placed
    bare = lambda words: re.sub(r"\s+of(?:\s+[A-Z][\w'’-]*)*(?=,|$)", "", words) if hit and hit.re is TOWN_OF else words  # "an old city of Karsk" is an old city
    out, what = [], re.sub(rf"^(?:{demands.FIRST}\s+)+", "", bare(signs.bare(main.words, wish).removesuffix(said)), flags=re.I)
    for one in placed:
        how = one.how.replace(f'inside_of="{main.name} > ', f'inside_of="{name} > ').replace(f'area="{main.name}"', f'area="{name}"')
        for made_so in reversed([*re.finditer(rf'new_area\(name="{re.escape(main.name)}"(?P<file>, tileset="[^"]*")?(?:, rooms="(?P<rooms>[^"]*)")?', how)]):  # the other way for a second try makes the same place, by the same name
            has = bare((made_so["rooms"] or "").replace(said, ""))
            has = has if what.lower() in has.lower() else ", ".join(filter(None, (f"{'an' if what[:1].lower() in 'aeiou' else 'a'} {what}", has)))  # the name says no more what it is
            has = f"{has}, a {water['what'].lower()}" if (water := BY_WATER.search(wish[:main.start])) and water["what"].lower() not in has.lower() else has
            how = f'{how[:made_so.start()]}new_area(name="{name}"{made_so["file"] or ""}, rooms="{has}"{how[made_so.end():]}'
        out.append(one._replace(how=how, place=name if one.place == main.name else one.place))
    return out


def fading(placed, those):
    """One call for how dark it is on each level, if it gets darker on the way down"""
    if not those[0].level:
        return placed
    dark = ("dim", "dark", "pitch black") if len(those) > 2 else ("dim", "pitch black")
    calls = ", then ".join(f'shape_terrain(area="{site.name}", steps=[{{"do": "mood", "what": "{dark[min(n, len(dark) - 1)]}"}}])' for n, site in enumerate(those))
    return [one._replace(how=calls) if one.kind == "mood" and re.search(r"\bdarker\b", one.words, re.I) else one for one in placed]
