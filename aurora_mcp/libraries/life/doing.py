"""What somebody does, from the words of a sentence or by their trade: "sits at the table", "patrols between the well and the gate", "works at the forge by day and drinks in the inn at
night", "*does a cartwheel*". It becomes local variables, the scripts in scripts/ and waypoints, by the rules of the game's own walk (x0_i0_walkway)."""
import functools
import hashlib
import random
import re
import zlib
from pathlib import Path
from typing import NamedTuple

import furniture
import mimes
import roomsense
import whereto

SCRIPTS = Path(__file__).with_name("scripts")
NIGHT_WALK = 0x00400000  # in NW_GENERIC_MASTER: NW_FLAG_DAY_NIGHT_POSTING, without which the game never looks at WN_ and NIGHT_ waypoints
WALKS = ("guard", "patrol")  # what the game's own script does, with its waypoints
LONG = ("sit", "sleep", "pray", "rest")


class Act(NamedTuple):
    do: str
    how: str = ""  # "at", "on", "behind", "around" ..., as it was said
    what: str = ""  # the place or thing, in the words of the sentence
    to: str = ""  # with whom
    stations: tuple = ()  # of a patrol
    dead: bool = False  # it "sleeps" for good: the same place, and nobody breathes, snores or talks


class Doing(NamedTuple):
    day: Act | None = None
    night: Act | None = None  # if it is something else from dusk to dawn
    says: tuple = ()  # its lines, "*...*" is shown
    also: tuple = ()  # what it does besides: "talk", "laugh", "drink", "cheer"
    huddle: bool = False  # close together was wanted
    row: bool = False  # and side by side in one line
    circle: str = ""  # "half" or "whole": around what they stand at

    @property
    def busy(self):
        return self.day or self.night

    @property
    def talks(self):
        return "talk" in self.also or any(act and act.do == "talk" for act in (self.day, self.night))


class Life(NamedTuple):
    """What has to be written so that somebody does it"""
    variables: dict  # {name: int, float or str}
    scripts: dict  # {field of the creature: script}
    waypoints: list  # [{"tag", "x", "y", "z", "turn", "variables"}]
    needs: list  # scripts of scripts/ that the module has to have


KEYED = r"organs?|pianos?|harpsichords?|spinets?|clavichords?"  # one goes to such an instrument, and carries none
IS_KEYED = re.compile(rf"\b(?:{KEYED})\b", re.I)
KEYS = re.compile(rf"\b(play(?:s|ing)?)\s+(?:on\s+)?(?:the|an?|his|her|its|their)\s+((?:(?!of\b|for\b)[\w'-]+\s+){{0,2}}?(?:{KEYED}))(?![\w'-])", re.I)
MUSIC = rf"{KEYED}|music|lutes?|harps?|flutes?|drums?|songs?|tunes?|instruments?|fiddles?|pipes?|sing(?:s|ing)"
ORDER = ("sleep", "sit", "guard", "patrol", "dance", "spar", "work", "sweep", "pray", "worship", "read", "play", "beg", "rest", "talk", "drink", "cheer", "laugh", "sway", "stand")  # what counts most if several are said
BESIDES = ("talk", "drink", "cheer", "laugh")  # what one does while sitting, too
ITS = r"(?:(?:the|an?|some|more|hot|fresh|clean|dirty|wet|dry|empty|heavy|cold|red|white|roast(?:ed)?|his|her|its|their|old|big|little|small|stolen|golden|precious|rare|ancient|dried|wooden|long|bubbling|boiling|steaming|simmering)\s+)*"
FOOD = (r"(?:food|feasts?|banquets?|drinks?|wine|ale|beer|mead|water|milk|tea|meals?|dish(?:es)?|dinner|supper|breakfast|lunch|cakes?|pies?|bread|soup|stew|porridge|fruits?|apples?|cheese|meat|chicken|ham|roasts?|trays?|plates?|platters?|cups?|goblets?|mugs?|jugs?|bottles?|"
        r"refreshments?)")
def forms(verbs):
    """"dig carry" -> digs|digging|carries|carrying"""
    out = []
    for verb in verbs.split():
        stem, twice = verb.rstrip("ey") if verb[-1] in "ey" else verb, verb[-1] if verb in ("dig", "chop", "split", "cut", "knit", "spin", "drag") else ""
        out.append(rf"{stem}(?:{'ies|ying' if verb[-1] == 'y' else 'es|ing' if verb[-1] == 'e' or verb.endswith(('sh', 'ch', 'x')) else f's|{twice}ing'})")
    return "|".join(out)


# what hands do, and only with what they do it to: "carries a sword" holds one, "picks a lock" is a thief, and a saw is a tool
HANDS = "dig chop split saw search stack gather collect rake plant water pick weed harvest reap cut plough plow till milk shear brush groom paint sew knit spin weave hang mine break carve shovel grind mix brew write polish carry haul drag roll lift pluck peel scrub wash rinse wring count weigh knead mow coil"
ENDS = r"(?=\s*(?:[,.;:]|$|(?:and|or|while|for|in|on|at|by|near|beside|behind|before|next|under|from|there|all|until|with)\b))"  # behind a verb that needs nothing more: "digs", but no "digs his heels in"
BROUGHT = r"(?:towels?|soap|(?:bed ?)?sheets?|blankets?|pillows?|linen|(?:fire)?wood|logs|hay|candles?|flowers?|roses|letters?|papers?|documents?|scrolls?|books?|medicines?|bandages?|herbs|potions?|tools|nails|gifts?|presents?|coal|ore)(?! (?:back|home|from)\b)"
OBJECT = (r"(?:graves?|holes?|ditch(?:es)?|trench(?:es)?|tunnels?|(?:fire)?wood|logs?|planks?|boards?|trees?|hay|branch(?:es)?|sticks|stones?|bricks?|rocks?|leaves|flowers?|herbs?|crops?|wheat|corn|apples?|berries|grapes?|fruits?|vegetables?|cabbages?|turnips?"
          r"|pumpkins?|potatoes|roses?|mushrooms?|seeds?|gardens?|(?:flower|herb|vegetable|rose) ?beds?|(?:vegetable|cabbage|pumpkin) patch(?:es)?|chests?|trunks?|carpets?|rugs?|fields?|soil|earth|cows?|goats?|sheep|horses?|pon(?:y|ies)|walls?|pictures?|portraits?|signs?|dress(?:es)?|scar(?:f|ves)|socks?|wool|honey|eggs?|towels?|(?:bed ?)?sheets?|blankets?|pillows?|curtains?|cloth(?:es)?|laundry|shirts?|linen|yarn|ore|coal|crystals?"
          r"|dough|grass|meadows?|lawns?|ropes?|chickens?|hens?|goose|geese|ducks?|leather|statues?|figures?|snow|dirt|sand|manure|flour|grain|potions?|medicines?|ale|beer|letters?|books?|notes?|glass(?:es)?|mugs?|tankards?|silver|boots|sacks?|crates?|barrels?|boxes|bales?|buckets?|trays?|bundles?|baskets?|bags?|loads?|jugs?|jars?|lanterns?|floors?|money|coins?|gold(?! ?(?:rings?|teeth|crowns?))|nuggets?|gems?|jewels?|loot|treasures?|days)")
LIES = r"(?<!\ba )(?<!\bthe )l(?:ies?|ying)(?: (?:asleep|awake|ill|sick|still|down|there|curled up|stretched out))*(?= (?:in|on|at|by|beside|next to|near|close to|before|in front of|around|against|between)\b)(?! in (?:wait|ambush)\b)"
BLADES = r"\w*swords?|spears?|\w*staffs?|staves|\w*axes?|weapons?|blades?|fists|clubs?|sticks?|maces?|daggers?|knives|knife|tridents?|halberds?|rapiers?|scimitars?|hammers?|whips?|flails?|nets?|shields?"  # what one fights with
CREEPS = r"(?:crawl|scuttl|skitter|slither|swarm|climb)(?:e?s|ing|e)? (?:over|across|along|up|up and down|on|about|around) (?:(?:the|its|their) )?(?:[\w-]+ )?(?:walls?|floors?|ceiling|ground|rocks?|stones?|ruins|webs?|bones|rubble|roofs?)(?![\w'-])"  # spiders, rats and snakes: nothing climbs a wall in the game
BLOCKS = r"(?:block|bar|obstruct)(?:s|ing)? (?:the|their|his|her|our) (?:[\w-]+ )?(?:road|way|path|bridge|entrance|exit|door|gate|pass|passage|street|stairs|tunnel)(?![\w'-])"
VERBS = {
    "sleep": rf"sleeps?|sleeping|is asleep|asleep|naps?|napping|snor(?:es?|ing)|dozes?|dozing|goes to (?:bed|sleep)|{LIES}",  # "a sick man lies in the bed", "two dogs lie at the fire"
    "sit": r"(?:sits?|sitting)(?: down)?(?! (?:on the (?:floor|ground)|(?:(?:there|tied|bound|chained|shackled|up|and|gagged) ?)*(?:tied|bound|chained|shackled))\b)|seated|enthroned|(?:plays?|playing|rolls?|rolling) (?:at )?(?:cards?|dice|chess|draughts|a game(?: of [\w'-]+)?)|gambles?|gambling|arm[- ]?wrestl(?:es?|ing)|(?:throw|deal|shuffl)(?:e?s|ing) (?:out )?(?:(?:the|his|her|some) )?(?:dice|cards)",  # one sits down for a game
    "guard": r"(?:guards?|guarding|protects?|protecting|watch(?:es|ing)? over)(?=\s+(?:the|an?|his|her|its|their|this|that|each|every)\b)|(?:stand(?:s|ing)?|on|keep(?:s|ing)?) (?:guard|watch)|stand(?:s|ing)? sentry|keep(?:s|ing)? (?:the )?(?:order|peace)",
    "patrol": r"patrol(?:s|l?ing)?|(?:flutter|scurr|scamper|flit|prowl|hop|circl)(?:y|ies|e?s|ying|t?ing|p?ing|e)?(?= (?:up and down|back and forth|to and fro|between|from|around|round|along|about|through|over)\b)|(?:mak(?:es?|ing)|walk(?:s|ing)?|do(?:es|ing)?) (?:his |her |their |its |the )?rounds|(?:walk|pac|stroll|wander|march)(?:e?s|ing|e)?(?= (?:up and down|back and forth|to and fro|between|from|around|round|along|about|across)\b| (?:through|over) (?:the|an?|his|her|their) (?!(?:[\w'-]+ )?(?:door|gate|window|wall|entrance)\b))|pac(?:es|ing)|(?:wander|roam|stroll)(?:s|ing)|roam(?= (?:the|its|their) )"
              rf"|{CREEPS}"
              r"|play(?:s|ing)? (?:hide[- ]and[- ]seek|tag|catch|ball|leapfrog)|chas(?:es?|ing) (?:each other|one another)|(?:runs?|running)(?= (?:up and down|back and forth|to and fro|between|around|round|along|about)\b)",  # children, a dog. Nobody runs in there, but they are on their way
    "dance": r"danc(?:es?|ing)|juggl(?:es?|ing)|perform(?:s|ing)?|tumbl(?:es?|ing)|caper(?:s|ing)?|entertain(?:s|ing)?",
    "spar": rf"(?:fight(?:s|ing)? (?:an?|the|their) (?:[a-z]+ )?duel(?: (?:with|against) (?:each other|one another))?|(?:fights?|fighting|brawls?|brawling|wrestles?|wrestling|spars?|sparring|duels?|dueling|duelling|fences?|fencing)(?: (?:(?:with|against) )?(?:each ?other|one another)|{ENDS}|(?= (?:with|against) ))|(?:trains?|(?<!in )training){ENDS}(?! with)|(?:trains?|training|practi[cs]es?|practi[cs]ing|drills?|drilling|exercis(?:es?|ing))(?= with (?:[\w'-]+ ){{0,3}}?(?:{BLADES})\b)|(?:box|kick)(?:es|ing)? (?:(?:with|against) )?(?:each ?other|one another)"
            r"|(?:trains?|training|practi[cs]es?|practi[cs]ing|drills?|drilling|exercis(?:es?|ing)) (?:(?:at|in|their|his|her|the|some) )*(?:sword ?play|sword ?fighting|fencing|fist ?fighting|wrestling|combat|fighting)|cross(?:es|ing)? (?:swords|blades))",
    "work": rf"(?:writ(?:es|ing) (?:[\w']+ ){{1,3}}down|tak(?:es|ing) (?:the )?(?:minutes|notes))|(?:cook(?:s|ing)|bak(?:es|ing)|stir(?:s|ring)) {ITS}{FOOD}(?: and {ITS}{FOOD})?|(?:bring(?:s|ing)|fetch(?:es|ing)) {ITS}{BROUGHT}(?: and {ITS}{BROUGHT})?|" + r"work(?:s|ing)?(?= (?:at|in|on|by|behind|near|there|under|beside|before|beneath|inside|outside|around|among|between|together|next to|in front of)\b|\s*(?:[,.]|$|and\b|during\b|all\b))|cook(?:s|ing)(?= )|(?:hammer(?:s|ing)|forg(?:es|ing))(?: (?:(?:an?|the|his|her|new|old|some|long|great|fine) )+(?:swords?|blades?|axes?|shields?|helm(?:et)?s?|armou?r|horseshoes?|nails?|iron|steel|daggers?|spears?|tools?|knife|knives|plough(?:share)?s?)(?![\w'-]))?|bak(?:es|ing)|stir(?:s|ring)|clean(?:s|ing)|wash(?:es|ing)(?: (?:the|his|her|its|some|their) [\w'-]+| (?:clothes|linen|laundry|dishes|shirts|sheets))?|(?:serv(?:es?|ing)|pour(?:s|ing)|bring(?:s|ing)|offer(?:s|ing)|carr(?:ies|ying)|fetch(?:es|ing)|prepar(?:es|ing)) " + rf"{ITS}{FOOD}(?: and {ITS}{FOOD})?" + r"(?: (?:to|for|from) (?:(?:the|all|his|her|their) )*[\w'-]+)?|feed(?:s|ing) (?:(?:the|his|her|its|their|an?|some) )[\w'-]+|count(?:s|ing) (?:(?:the|his|her|their|some|all) )*(?:coins?|money|gold|silver)|serv(?:es?|ing)(?=\s*(?:[ ,.;]|$))|tend(?:s|ing)(?= )|" + rf"(?:{forms(HANDS)})(?: up| down)? {ITS}{OBJECT}(?: and {ITS}{OBJECT})?|" + r"(?:mend|repair|patch|sew|weav|knit|carv|polish|sharpen|sort|pack|load|unload)(?:e?s|e|t?ing)? (?:(?:an?|the|his|her|its|their|some|old|torn|broken|fishing|wooden|big|little)\s+)*(?:nets?|sails?|boats?|clothes|baskets?|ropes?|crates?|barrels?|shoes?|fences?|roofs?|carts?|wagons?|wheels?|chairs?|tables?|doors?|armou?r|shields?|axes?|spears?|blades?|tools?|toys?|wood|swords?|knife|knives|fish)\b|chop(?:s|ping)|" + rf"(?:dig(?:s|ging)(?: for {ITS}[\w'-]+)?|knit(?:s|ting)|knead(?:s|ing)){ENDS}|tast(?:es|ing) {ITS}{FOOD}|wip(?:es|ing)(?: down)?(?= (?:the|his|her|its|their|an?|some)\b)|light(?:s|ing) {ITS}(?:candles?|lamps?|lanterns?|torch(?:es)?|incense)"
            + rf"|rock(?:s|ing) (?:the|an?|his|her|their) (?:baby|babies|cradle|child|infant)(?: to sleep)?|ring(?:s|ing) {ITS}bells?|keep(?:s|ing) {ITS}(?:books|accounts|ledgers?)",
    "sweep": r"sweep(?:s|ing)?|scrub(?:s|bing)?|mop(?:s|ping)",
    "worship": r"worship(?:s|p?ing)?|chant(?:s|ing)",
    "pray": r"pray(?:s|ing)?|kneel(?:s|ing)?|meditat(?:es?|ing)",
    "read": r"read(?:s|ing)?(?= (?:an?|the|his|her|in|from|at|some|by|old)\b|\s*(?:[,.]|$|and\b))|stud(?:ies|ying)",
    "play": r"play(?:s|ing) (?:(?:the|an?|his|her|some|on|for|sad|old|merry) ?)*(?:music|lutes?|harps?|flutes?|drums?|songs?|tunes?|instruments?|fiddles?|pipes?)|sing(?:s|ing)|mak(?:es|ing) music|beat(?:s|ing) (?:(?:the|an?|his|her|its|big|old|war|little) )+drums?|" + rf"(?:strum(?:s|ming)|drumming|(?<!the )(?<!with )(?<!and )(?<!his )(?<!her )(?<!of )(?<!war )(?<!big )(?<!two )(?<!some )drums){ENDS}"
            r"|play(?:s|ing)(?=\s*(?:[,.;]|$)|\s+(?:for|by|at|near|beside|next to|before|in|on|and)\b(?! (?:an?|the|his|her|some) (?:lute|harp|flute|drum|fiddle|pipe)))",  # a bard who only "plays"
    "beg": r"beg(?:s|ging)(?: for (?:coins?|money|food|alms))?",
    "rest": r"rest(?:s|ing)?(?= )|(?:sits?|sitting|lies|lying|is|are)(?: there)? (?:tied|bound|chained|shackled)(?: up)?(?: and gagged)?|(?:is|are) (?:(?:badly|very|gravely|so|quite|only) )?(?:sick|ill|wounded|hurt|injured)|sit(?:s|ting)? on the (?:floor|ground)|lounges?|lounging|squat(?:s|ting)?|hunker(?:s|ing)?(?: down)?",
    "talk": r"haggl(?:es|ing)|bargain(?:s|ing)|flirt(?:s|ing)|talk(?:s|ing)?|chat(?:s|ting)?|gossip(?:s|ing)?|convers(?:es?|ing)|speak(?:s|ing)?(?= (?:with|to)\b)|argu(?:es?|ing)|(?:quarrel|bicker)(?:s|ing)?|squabbl(?:es?|ing)|complain(?:s|ing)?|discuss(?:es|ing)?|whisper(?:s|ing)?(?= (?:with|to)\b)|debat(?:es?|ing)"
            r"|(?:hold|giv|mak|deliver)(?:e?s|ing) (?:(?:an?|the|his|her|their|long|short|solemn|fiery) )*(?:speech(?:es)?|sermons?|lectures?|address|eulogy)|preach(?:es|ing)?",
    "drink": r"(?:drink(?:s|ing)|eat(?:s|ing)) " + rf"{ITS}{FOOD}(?: and {ITS}{FOOD})?" + r"|drink(?:s|ing)|toast(?:s|ing)|feast(?:s|ing)|eat(?:s|ing)|din(?:es|ing)",
    "cheer": r"cheer(?:s|ing)?|applaud(?:s|ing)?|celebrat(?:es?|ing)",
    "laugh": r"laugh(?:s|ing)?|giggl(?:es?|ing)|chuckl(?:es?|ing)",
    "sway": r"sways?|swaying|stagger(?:s|ing)?|hiccup(?:s|ing)?|is (?:very |quite |a little )?(?:drunk|tipsy)|drunken|tipsy|drunk(?=\s*(?:[,.;]|$|m[ae]n\b|wom[ae]n\b|guests?\b|sailors?\b|nobles?\b|farmers?\b|patrons?\b|soldiers?\b|dwar))",
    "stand": rf"{BLOCKS}|" + r"stand(?:s|ing)?|watch(?:es|ing)?(?=\s*(?:$|[.,;:!?\n]|(?:in silence|silently|quietly|closely|from|and)\b))|lead(?:s|ing)?(?= at\b)|wait(?:s|ing)?|listen(?:s|ing)?|graz(?:es?|ing)|warm(?:s|ing)? (?:his|her|their|its) (?:cold |old )?(?:hands|feet|fingers|toes|back|backs|paws)|(?:look|gaz|star|peer)(?:e?s|ing)(?: silently| sadly| dreamily| quietly)? (?:out|up|down|far)(?: (?:over|across|at|to|into|towards?|from) (?:the|his|her|their) [\w'-]+)?(?! (?:for|on|of)\b)|(?:gaz|star)(?:es|ing)(?= (?:at|into) (?:the|his|her|an?) (?:fire|flames|hearth|fireplace|well|statue|altar|throne|picture|painting|grave)\b)|(?<!sells )(?<!buys )(?<!catches )(?<!guts )(?<!cleans )(?<!dries )(?<!with )(?<!and )(?<!of )(?<!two )(?<!three )(?<!some )(?<!the )fish(?:es|ing)(?=\s*(?:[,.;]|$|and\b|all\b))|(?:cross|fold)(?:es|ing) (?:his|her|their) arms|(?:lean(?:s|ing)|hid(?:es|ing)|(?:lurk|sneak|creep|slink|prowl)(?:s|ing)|fish(?:es|ing)|crouch(?:es|ing))(?= (?:in|on|at|by|behind|beside|next to|near|against|under|among|over|around|between|from|there)\b(?! (?:an?|the|his|her) (?:stick|staff|spear|cane|crutch)))",  # the game has no movement for it, so the place is what counts
}
SEVERAL = {  # the same of more than one: "servants bring wine", "two guards who sit there and drink"
    "patrol": rf"wander|roam|haunt|stroll|prowl|{CREEPS}",
    "work": rf"(?:{HANDS.replace(' ', '|')})(?: up| down)? {ITS}{OBJECT}(?: and {ITS}{OBJECT})?|" + r"(?:serve|pour|bring|offer|carry|fetch|prepare|cook|bake|stir) " + rf"{ITS}{FOOD}(?: and {ITS}{FOOD})?|(?:bring|fetch) {ITS}{BROUGHT}(?: and {ITS}{BROUGHT})?" + r"(?: (?:to|for|from) (?:(?:the|all|his|her|their) )*[\w'-]+)?|feed (?:(?:the|their|some) )?[\w'-]+|write (?:[\w']+ ){1,3}down|take (?:the )?(?:minutes|notes)|(?:cook|hammer|forge|bake|stir|clean|tend|chop|wash|knit|sew|weave|dig|spin|paint|train)(?= |$)",
    "drink": r"(?:drink|eat) " + rf"{ITS}{FOOD}(?: and {ITS}{FOOD})?" + r"|drink|eat|dine|feast",
    "play": rf"play(?= at the (?:[\w'-]+ ){{0,2}}?(?:{KEYED})\b)|" + r"play (?:(?:the|an?|their|some|sad|old|merry) ?)*(?:music|lutes?|harps?|flutes?|drums?|songs?|tunes?|instruments?|fiddles?|pipes?)|sing|make music",
    "read": r"study",
    "beg": r"beg",
    "stand": rf"{BLOCKS}|" + r"(?:lean|hide|lurk|sneak|creep|slink|fish|crouch)(?= (?:in|on|at|by|behind|beside|next to|near|against|under|among|over|around|between|from|there|here)\b)",
}
THOSE = r"(?:[^\W\d_]*[^\W\d_s]s|\w*men|women|children|\w*people|\w*folk)"
ARE_SEVERAL = re.compile(rf"\W*(?:[^:]*:)?\W*(?:[\w'-]+\s+){{0,4}}?{THOSE}(?![\w'’-])", re.I)
GOES_ON = re.compile(rf"(?:{THOSE}|\b(?:who|that|and|then|also|they|both|all))\W*$", re.I)
BEFORE_NOUN = r"sleeping|sitting|seated|patrolling|dancing|juggling|praying|kneeling|reading|singing|begging|talking|chatting|gossiping|arguing|drinking|cheering|laughing|resting|sweeping|working|standing|waiting|swaying|staggering|drunken|tipsy|drunk(?=\s+(?:m[ae]n|wom[ae]n|guests?|sailors?|nobles?|farmers?|patrons?|soldiers?|dwar(?:f|ves))\b)"  # "a dancing jester"
WHERE = furniture.NEXT_TO + r"|in front of|on both sides of|all around|next to|close to|inside|at|on|in|by|near|beside|before|behind|around|round|along|against|outside|over|underneath|under|beneath"  # those of several words first
OF_THE_BODY = r"(?!(?:his|her|their|its|both|each)\s+(?:(?:left|right|own|bare)\s+)?(?:heads?|necks?|hands?|shoulders?|fac(?:e|es)|foot|feet|belts?|backs?|collars?|waists?|hips?|sides?|arms?|legs?|fingers?|chests?|brows?|ears?|nos(?:e|es)|laps?|hair)\b)"  # "a wreath on her head" is worn there, and nobody goes to the head of the table for it
ROOMS = ("doors?|doorways?|gates?|gateways?|entrances?|exits?|walls?|corners?|(?:open )?(?:middle|cent(?:er|re))|head|end|thrones?|seats?|tables?|beds?|fires?|hearths?|forges?|anvils?|altars?|bars?|counters?|stoves?|wells?|fountains?|stalls?|statues?|"
         "stages?|gallows|scaffolds?|platforms?|podiums?|dais|cells?|cages?|pens?|pigst(?:y|ies)|sheepfolds?|paddocks?|corrals?|dance floor|floor|ground|crowd|" + furniture.UNNAMED)  # what is there without being furniture, or has a shorter name
FAR = r"rooms? \d+(?:[+&]\d+)*|inns?|taverns?|houses?|homes?|barracks|temples?|church(?:es)?|castles?|kitchens?|bedrooms?|library|libraries|shops?|market(?:place)?|squares?|gardens?|courtyards?|halls?|rooms?|towers?|bridges?|docks?|streets?|fields?|stables?|mines?|smithy|camps?|cellars?|huts?|cottages?|cabins?|farmhouses?|barns?|(?:wind|water)?mills?|shacks?|school(?:house)?s?|manors?|palaces?|lighthouses?|shrines?|monaster(?:y|ies)"
SMALL = r"(?:(?:the|an?|his|her|its|their|each|every|both|some|this|that|either)\s+)*"
DAY, NIGHT = r"(?:by day|(?:during|in) the day(?:time)?|at daytime|in daylight|all day(?: long)?|until dusk|(?:at|until|till) (?:noon|midday))", r"(?:at night|by night|(?:during|in) the night|at nighttime|after dark|all night(?: long)?|when it is dark)"
OFTEN = r"in (?:complete |total )?silence|silently|happily|quietly|loudly|merrily|slowly|together|there|always|peacefully|lazily|proudly|back and forth|up and down|to and fro|wildly|for the (?:king|queen|guests|crowd|lord|lady|court)|all day|heartily|drunkenly|(?:about|around)(?=\s*(?:[,.;]|$|and\b|with\b))"
VILLAGE = r"(?:(?:whole|entire) )?(?:village|town|hamlet|settlement|city)"  # for whoever patrols it: past all of its houses
ANY_STOP = (rf"(?:the|an?|his|her|its|their)\s+(?:(?!(?:{WHERE}|through|across|between|from|with|to|about|and|then|via|of|for)\b)[\w'-]+\s+){{0,2}}?(?!(?:morning|evening|night|day|dawn|dusk|noon|midnight|start|beginning|left|right|side|other|one)\b)[\w'-]+"
            r"(?=\s*(?:$|[,.;:!?)]|\b(?:and|to|via|then|back|by|at|during|in|on|all|every|each|with|who|that|which|while|when|until|again|for|but|or)\b))")
LINK = r"(?:[\s,;]*\b(?:and|who|that|which|while|then|they|he|she|it|is|are|was|were|also|both|all|always|just|shall|should|will|must|to|busy|(?:have|let|make|makes) (?:him|her|them|it)|busy)\b)*[\s,;]*"
A_NOUN = r"\b(?:an?|the|his|her|its|their|with|for|of)\s+$"  # before "a sleeping cat", "a drinking horn"
SO_MANY = rf"\W*(?:[^:]*:)?\W*(?:(?!some\b)(?:{whereto.COUNTS})|many|these|those|all(?: the)?)\s+(?:(?!(?:who|that|which|and|of)\b)[\w'-]+\s+){{0,2}}$"  # before "four old cooks in the kitchen": of several nobody says "cooks"
FLAT = r"(?:[\w'-]+ ){0,2}(?:rugs?|carpets?|blankets?|mats?|pelts?|furs?|hides?|grass|sand|straw|cushions?)"  # one sits on these as on the ground
IN_A_ROW = re.compile(rf"\s+in (?:an?|the|their) (?:(?:long|straight|single|neat|tidy) )?(?:row|line|queue)(?=\s*(?:$|[,.;:!?]|(?:{WHERE}|and|who)\b))", re.I)
TOGETHER = r"\b(?:hand in hand|arm in arm|in a (?:tight |small |dense |close |half[- ]?|semi-?)?(?:crowd|huddle|group|circle|bunch|heap|cluster)|huddled(?: together)?|crowded(?: together)?|close together|shoulder to shoulder|side by side|tightly packed)\b"
IN_A_CIRCLE = re.compile(r"\bin an? (?:(?:wide|small|large|tight|close|neat) )?(?P<half>half[- ]?|semi-?)?circle\b", re.I)
QUOTE = r"(?:\"[^\"]*\"|“[^”]*”)"


# what somebody shows now and then, in a line that au_life plays with its movement: "two servants bow to the king". {} stands for the words themselves: "points at the thief"
WHOM = r"(?:\s+(?:(?:to|before|at|towards?)\s+)?(?:(?:(?:the|his|her|their|its|each|every|all|any)\s+)+[\w'-]+|every(?:body|one)|them|him|her|people|guests|visitors|strangers))?"
# "mourns the death of her husband", "mourn for their king": whom they weep for, and who isn't there
MOURNED = r"\s+(?:for\s+|over\s+)?(?!(?:at|in|on|by|beside|near|before|with|and|alone|together|there|here|who|while|every|all)\b)(?:(?:the|his|her|their|an?)\s+)?(?:(?:death|loss|passing|fate|fall)\s+of\s+)?(?:(?:the|his|her|their|an?)\s+)?(?:(?:dead|lost|late|old|fallen|young|only|little|beloved)\s+)?[\w'’-]+"
GESTURES = {"*bows*": rf"(?<!with )(?<!and )(?<!or )(?<!, )(?<!their )(?<!his )(?<!her )(?<!two )(?<!three )(?<!long )(?<!short )(?<!of )bows(?=\s*(?:[,.;!?]|$))|bow(?:s|ing)?(?=\s+(?:to|before|deeply|low|down)\b)(?:\s+(?:deeply|low|down))*{WHOM}", "*curtsies*": rf"curts(?:y|ies|eys?|ying|eying)(?:\s+(?:deeply|low))*{WHOM}", "*salutes*": rf"salut(?:es?|ing){WHOM}", "*waves*": rf"wav(?:es?|ing){WHOM}",
            "*greets everybody*": rf"(?:greet(?:s|ing)?|welcom(?:es?|ing)){WHOM}", "*yawns*": r"yawn(?:s|ing)?|(?:is |are )?half[- ]asleep|(?:is |are )?(?:very )?(?:sleepy|drowsy)(?=\s*(?:[,.;]|$))", "*coughs*": r"cough(?:s|ing)?", "*whistles*": r"whistl(?:es?|ing)", "*weeps*": rf"weep(?:s|ing)?|cr(?:ies|ying)|sob(?:s|bing)?|mourn(?:s|ing)?(?:{MOURNED})?",
            "*shivers*": r"shiver(?:s|ing)?|trembl(?:es?|ing)", "*murmurs*": r"(?:murmur|mutter|mumbl)(?:e?s|ing|e)?", "*hums*": r"hum(?:s|ming)?(?: (?:an?|the|his|her) (?:[\w'-]+ )?(?:tune|song|melody|lullaby))?",
            "*shouts*": r"(?:(?:shout|yell)(?:s|ing)?|call(?:s|ing)? out|cr(?:y|ies|ying) out|announc(?:es?|ing)|proclaim(?:s|ing)?)(?: (?:loudly|angrily))?(?: (?:the|his|her|their) (?:[\w'-]+ )?(?:news|hours?|time|wares|goods|names?)| at (?:(?:the|his|her|their|an?) [\w'-]+|them|him|everybody|everyone))?",
            "*howls*": r"howl(?:s|ing)?(?: at the moon)?", "*growls*": r"(?:growl|snarl)(?:s|ing)?|(?:fight|squabbl|quarrel|bicker)(?:e?s|ing|e)? over (?:an?|the|some) [\w'-]+(?: of [\w'-]+)?", "*barks*": r"bark(?:s|ing)?", "*bleats*": r"bleat(?:s|ing)?", "*moos*": r"moo(?:s|ing)?", "*neighs*": r"neigh(?:s|ing)?|whinn(?:y|ies|ying)", "*clucks*": r"cluck(?:s|ing)?", "*meows*": r"(?:meow|miaow|mew)(?:s|ing)?",
            "*purrs*": r"purr(?:s|ing)?", "*scratches the head*": r"scratch(?:es|ing) (?:his|her|their|its) (?:heads?|chins?|beards?|necks?|ears?)", "*thinks*": rf"(?:think|ponder|brood)(?:s|ing){ENDS}(?: (?:about|over) (?:the|his|her|an?) [\w'-]+)?",
            "*nods*": rf"nod(?:s|ding)(?! off){WHOM}", "*shrugs*": r"shrug(?:s|ging)?(?: (?:his|her|their) shoulders)?", "*smokes a pipe*": r"smok(?:es|ing) (?:an?|his|her|their) (?:[\w'-]+ )?pipes?", "*{}*": r"points?(?= (?:at|to|towards?)\b) (?:at|to|towards?) (?:(?:the|an?|his|her|their) )?[\w'-]+", "*stretches*": r"stretch(?:es|ing)(?! (?:from|along|to)\b)"}
WATER = r"(?:piers?|docks?|quays?(?:ide)?|whar(?:f|fs|ves)|jett(?:y|ies)|shores?|harbou?r|water(?:front|side)?|(?:ponds?|lakes?|rivers?|streams?|brooks?|creeks?|seas?|ocean)(?: ?(?:side|banks?|shores?)\b)?(?!\s+(?:air|breeze|wind|chest|captain)))(?:['’]?s edge)?"  # the edge of the water, where a tile shows them and no thing has that name
AT_WATER = r"fisher|sailor|angler|ferrym[ae]n"  # who works there, if nobody says where
WOODS = r"(?:(?:woods?|forests?|trees)(?:['’]?s)? edge|tree[- ]?line|(?<=the )(?:woods?|forests?|trees)|woodlands?|thickets?|undergrowth)"  # where the trees begin, which a tile shows. "Wood" alone is what somebody chops
RIVER = re.compile(r"(?:river|stream|brook|creek)", re.I)  # an area with a lake as well has two kinds of shore
PATHS = r"(?:(?:(?:foot ?|cart )?paths?|roads?|roadside|wayside|streets?|lanes?|trails?)(?:['’]?s edge)?)"  # what a tile shows between the houses, and no thing has that name
A_WAY = r"(?:(?:old|long|dark|deep|dusty|muddy|narrow|wide|winding|quiet|lonely|busy|main|forest|village) )?"  # what a road or a wood is like
EDGE = re.compile(rf"\bthe (?:very )?(?:(?:edge|fringe|border|rim|bank|shore)s?|sides?(?= of (?:the|an?) (?:{A_WAY}{PATHS}))) of (?:the|an?) {A_WAY}(?P<of>[\w'’-]+)", re.I)
DOWN = re.compile(rf"\b(?P<does>(?:walk|stroll|wander|march|pac|run)(?:n?ing|e?s|e)?) (?:up and down|up|down) (?=(?:the|an?) {A_WAY}{PATHS}\b)", re.I)  # "walks down the road" is along it
FISHES = re.compile(r"\b(?P<does>fish(?:es|ing)?(?: for [\w'-]+)?|angl(?:es?|ing)) in (?=(?:the|an?) )", re.I)  # nobody stands in the pond for that


@functools.cache
def places():
    """The words for places and furniture, the long ones first"""
    known = "|".join(said for role, said in furniture.CALLED.items() if role not in ("plate", "cup", "food", "roast", "bottle", "books", "meat", "sacks", "maps", "fish", "scroll", "cloth", "glass"))
    return rf"(?:(?:church |temple |grand )?(?:{KEYED})|{known}|{WATER}|{WOODS}|{PATHS}|{whereto.GREEN}|{ROOMS}|{FAR})(?:\s+(?:door|gate|wall)s?)?"


INTO = re.compile(r"\b(?P<looks>(?:gaz|star)(?:es?|ing)(?: \w+ly)?) into (?=(?:the|his|her|an?) (?:fire|flames|hearth|fireplace|well)\b)", re.I)  # who stares into the fire stands at it


def with_its_edge(text):
    """ "The edge of the wood" said as "the wood's edge", which is one place and has its name in front, and "among the trees" as "in the trees" """
    text = re.sub(r"\bthe (?:far|very|other|opposite) (?=end\b)", "the ", text, flags=re.I)  # the end of a room is the one far from its door
    text = DOWN.sub(lambda hit: f"{hit['does']} along ", FISHES.sub(lambda hit: f"{hit['does']} at ", text))
    return re.sub(r"\b(?:among|amongst|between) (?=the (?:trees|bushes)\b)", "in ", EDGE.sub(lambda hit: f"the {hit['of']}'s edge", text), flags=re.I)


@functools.cache
def to_there():
    """"walks to the well", as long as they do nothing else there: "walks to the bar and drinks" is somebody who drinks at the bar"""
    return re.compile(rf"\b(?P<does>walk|run|stroll|march|hurr|stagger|limp|shuffl|wander)(?P<ends>e?s|ies|ing|ying|y|e)?(?P<to>\s+(?:(?:over|down|up|across|back|slowly|quickly|off)\s+)?to\s+(?=(?:the|an?|his|her|their|its)\s)(?P<goal>(?:the|an?|his|her|their|its)\s+(?:[\w'’-]+\s+)??{places()})"
                      rf"(?:\s+and\s+back(?:\s+again)?)?)(?=\s*(?:$|[.;:!?\n])|,?\s+without weapons\b|\s+(?:with|{DAY}|{NIGHT})(?![\w'’-])|,?\s+(?:and|while|but)\s+(?:an?|the|two|three|four|five|six|\d+)\s)", re.I)


def there_and_back(text):
    """The same as a way with one stop, from which they come back: see understood"""
    return to_there().sub(lambda hit: f"walk{'ing' if (hit['ends'] or '').lower().endswith('ing') else 's' if (hit['ends'] or '').lower().endswith('s') else ''} from {hit['goal']} to {hit['goal']}", text)


def shown(words):
    """The line that shows what these words begin with, such as "*weeps*" for "weeps at the grave", or "" """
    return next((line.format(words[:hit.end()]) for line, said in GESTURES.items() if (hit := re.match(rf"(?:{said})(?![\w'-])", words, re.I))), "")


def named(names):
    """The same with what stands in the area, by name"""
    own = [f"{re.escape(name)}(?:e?s)?" for name in sorted({str(name).lower() for name in names}, key=lambda one: (len(one), one), reverse=True) if len(name) > 2 and not re.fullmatch(r"\W*", name)]
    return f"(?:{'|'.join([*own, places()])})"


def covered(text):
    """The text with spaces instead of all that somebody says, at the same length"""
    return re.sub(rf"{QUOTE}|\*[^*]+\*", lambda hit: "\0" * len(hit[0]), text)


ARMS = (r"(?:(?:cross|long|short)?bows?|(?:short|long|great|broad)?swords?|(?:battle|hand|great)?axes?|spears?|clubs?|daggers?|knives|knife|maces?|(?:war)?hammers?|halberds?|scythes?|pikes?|tridents?|scimitars?|rapiers?|flails?|whips?|sickles?|staffs?|staves|shields?|slings?|torch(?:es)?|lances?|cudgels?|pitchforks?)")

CROSSES = re.compile(r"\bcross(?:(?P<one>es)|(?P<ing>ing))?(?=\s+(?:the|an?|their|his|her|its)\s+(?!(?:[\w'’-]+\s+)?(?:arms?|legs?|fingers?|hands?|swords?|blades?|line|hearts?|minds?|paths?)\b))", re.I)  # "crosses the dunes": over them, and back again


# Words for which nobody in the game has a movement or a place of their own, with all that belongs to them, and the nearest that somebody can do
STANDS_FOR = tuple((re.compile(rf"\b(?:{verb})(?:(?P<one>e?s|ies)|(?P<ing>\w?ing|ying)|e|y)?\s+{what}(?![\w'’-])", re.I), *does.partition(" ")[::2]) for verb, what, does in (
    (r"drift|float|glid|hover", r"(?:(?:silently|slowly|sadly)\s+)?(?:between|among|through|around|across|along|over|above)\s+(?:the|an?|his|her|its|their|old)\s+(?:[\w'’-]+\s+)??[\w'’-]+", "wander"),  # a ghost
    (r"mop|wip", r"(?:up\s+)?(?:the|an?|some|his|her|their)\s+(?:[\w'’-]+\s+)??(?:puddles?|spills?|spilled\s+\w+|blood|floors?|mess|beer|wine|water|slime)", "sweep"),
    (r"hack|chip|hew|pick", r"(?:away\s+)?at\s+(?:the|an?|some)\s+(?:[\w'’-]+\s+)??(?:veins?|seams?|rocks?|stones?|walls?|ore|coal)(?:\s+of\s+(?:pure\s+)?\w+)?", "break rocks at the wall"),  # of a vein nothing stands there, and in the middle of the cave they hacked at the air
    (r"soak|bath|relax|loung|bask", r"(?:together\s+)?in\s+the\s+(?:(?:hot|warm|steaming|cold|clear)\s+)*(?P<where>(?:water|pool|bath|(?:bath|hot)?[ -]?tub)s?)", "sit on the ground in the"),
    (r"sleep|snor|doz|nap", r"over\s+(?:his|her|their|the|an?|some)\s+(?:[\w'’-]+\s+)??(?:books?|papers?|letters?|ledgers?|maps?|scrolls?|notes|work)", "sleep at the desk"),
    (r"play", r"with\s+(?:an?|the|his|her|their|some)\s+(?:[\w'’-]+\s+)??(?:dolls?|toys?|marbles|(?:wooden\s+)?blocks|puppets?)", "sit on the ground"),
    (r"stud", r"(?:an?|the|his|her|their|some)\s+(?:old\s+|ancient\s+|strange\s+)*(?P<where>(?:[\w'’-]+\s+)??(?:statues?|altars?|murals?|paintings?|portraits?|tapestr(?:y|ies)|inscriptions?|runes?|carvings?|tombs?|sarcophagus|skeletons?|machines?|globes?|telescopes?))", "stand before the"),
    (r"build|mak|roll", r"(?:an?|the|another|their)\s+(?:big\s+|small\s+|huge\s+|little\s+)*(?P<where>snow ?m[ae]n|snow ?wom[ae]n|rafts?|sand ?castles?|scarecrows?|barricades?)", "work at the"),
    (r"coil|curl", r"(?:up\s+|itself\s+)?a?round\s+(?:the|an?|his|her|its|their)\s+(?P<where>(?:[\w'’-]+\s+)??[\w'’-]+)", "rest beside the"),  # a snake
    (r"curl", r"up(?=\s+(?:by|at|on|in|beside|before|near|next|under)\b|\s*$)", "sleep"),
    (r"climb", r"(?:back\s+)?(?:down|up)\s+(?P<where>to\s+(?:the|an?)\s+(?:[\w'’-]+\s+)??[\w'’-]+)", "walk"),
    (r"practi[cs]|learn|tr", r"(?:to\s+)?pick(?:ing)?\s+(?:an?|the|some|old)\s+(?:[\w'’-]+\s+)??locks?", "work"),
    (r"pick", r"(?:at\s+)?(?:an?|the|his|her|some|old|rusty)\s+(?:[\w'’-]+\s+)??locks?(?:\s+of\s+(?:an?|the)\s+(?:[\w'’-]+\s+)??[\w'’-]+)?", "work"),
    (r"marr|wed", r"(?:them|the\s+(?:(?:young|happy|royal)\s+)?(?:couple|pair|two|bride\s+and\s+(?:the\s+)?groom))", "give a sermon"),
))
OVER_THE_WALL = re.compile(r"\b(?:look|peer|gaz|star|lean|peek)(?P<ends>e?s|ing|e)?\s+(?:out\s+)?over(?=\s+(?:the|an?|his|her|its|their)\s+(?:[\w'’-]+\s+)??(?:walls?|fences?|railings?|battlements?|parapet|gates?|hedges?|balcony|counter|bar|cliff|edge)\b)", re.I)  # who does that stands at it
WATCHED = re.compile(r"\bwatch(?P<ends>es|ing)?(?=\s+the\s+(?:gallows|scaffold|stage|hanging|execution|fire|flames|campfire|bonfire|river|sea|waves|fountain|arena)(?![\w'’-]))", re.I)  # they look at it, and guard nothing
OPEN_LAND = re.compile(rf"\b(?:walk|march|stroll|wander|trudge|rid)(?P<ends>e?s|ing|e)?\s+(?:across|through|over)\s+(?:the|an?)\s+(?:[\w'’-]+\s+)??(?:dunes?|sands?|desert|grass|snow|ice|plains?|moors?|heath|wasteland|hills?|meadows?|steppe|wilderness|marsh|swamp|clearing|glade|woods?|forest|trees)(?![\w'’-])", re.I)  # no thing and no tile is called so, for it is all around them


def over_it(text):
    does = CROSSES.search(str(text)) or OPEN_LAND.search(str(text)) or WATCHED.search(str(text)) or next((hit for said, *_ in STANDS_FOR if (hit := said.search(str(text)))), None)
    one = "" if does and ARE_SEVERAL.match(str(text)[:does.start()]) else "s"  # "crosses" ends like several do, and is no noun. "a herd of six camels crosses": what is left of it are six camels, and they cross
    walks = CROSSES.sub(lambda hit: f"walk{one * bool(hit['one'])}{'ing' * bool(hit['ing'])} across", str(text))
    walks = OVER_THE_WALL.sub(lambda hit: f"stand{dict(ing='ing', s='s', es='s').get((hit['ends'] or '').lower(), '')} at", walks)
    walks = re.sub(r"(?<=before the )(?:hanging|execution)\b", "gallows", WATCHED.sub(lambda hit: f"stand{dict(ing='ing', es='s').get((hit['ends'] or '').lower(), '')}{' in a half circle' * (not one)} before", walks))
    for said, verb, what in STANDS_FOR:
        going = {"sit": "sitting", "wander": "wandering"}.get(verb, f"{verb.removesuffix('e')}ing")
        walks = said.sub(lambda hit: " ".join(filter(None, (going if hit["ing"] else verb + one * bool(hit["one"]), what, hit.groupdict().get("where")))), walks)
    return OPEN_LAND.sub(lambda hit: f"wander{dict(ing='ing', s=one, es=one).get((hit['ends'] or '').lower(), '')}", walks)


FOUGHT_WITH = re.compile(rf"\s+with\s+(?:(?!(?:and|the|his|her|each|one)\b)[\w-]+\s+){{0,3}}?(?:{BLADES})(?![\w'’-])", re.I)  # "fight with wooden swords on the stage": where they do it comes behind
FIGHTS = re.compile(rf"(?P<does>\b(?:fights?|fighting|spars?|sparring|duels?|dueling|duelling|fences?|fencing)){FOUGHT_WITH.pattern}(?=\s+(?:on|in|at|before|beside|near|by|around|behind|under)\s)", re.I)
HELD = re.compile(rf"(?P<does>\s+(?:who\s+|that\s+)?(?:stands?|sits?|waits?|(?:guards?|watch(?:es)?)(?=\s+(?:the|an?|his|her|its|their)\b)|walks?|patrols?|leans?|kneels?|sleeps?|rests?|lies?|wanders?|works?|hides?)\b(?:(?!\bwith\b)[^,.;:])*?)(?P<arms>\s+with\s+(?:(?!(?:and|the|his|her)\b)[\w-]+\s+){{0,3}}?{ARMS}(?:\s+and\s+(?:an?\s+)?(?:[\w-]+\s+)?{ARMS})?)(?=\s*(?:$|[,.;]))", re.I)


APART = "apart"
DEAD = r"(?:dead|slain|lifeless|murdered)"
LIES_DEAD = re.compile(rf"\b(?:(?P<one>is|lies|lying)|are|lie)\s+(?:there\s+)?{DEAD}(?![\w-]|\s+(?:drunk|tired|asleep|set|silent|certain|sure|serious|against|by|wrong|right)\b)", re.I)  # "the king is dead", "lies dead before the throne"
A_DEAD = re.compile(rf"^(?P<before>\W*(?:[^:]*:)?\W*(?:(?:an?|the|some|old|young|poor|{whereto.COUNTS})\s+){{0,3}}){DEAD}\s+(?!(?:tired|drunk|end|weight|wood|trees?|leaves)\b)(?!(?:[\w-]+\s+){{0,2}}[\w-]+['’])(?=[\w])", re.I)
UNDEAD = re.compile(r"\b(?:ghosts?|spirits?|undead|skeletons?|zombies?|phantoms?|wraiths?|specters?|spectres?|ghouls?)\b", re.I)  # these are dead and walk
QUARRELS = re.compile(r"\b(?:fight|squabbl|quarrel|bicker)(?P<ending>e?s|ing|e)?\s+over\s+(?:(?:an?|the|some|this|that|their|his|her)\s+)+(?P<what>(?:[\w'-]+\s+){0,2}?[\w'-]+(?:\s+of\s+[\w'-]+)?)(?=\s*(?:$|[,.;:!?]|\b(?:and|who|while|with|at|in|on|by|near|next|beside|before|behind|under)\b))", re.I)
BEGS = re.compile(r"\b(?P<begs>beg(?:s|ging)?)\s+for\s+(?!(?:coins?|money|food|alms)\b)(?P<what>(?:[\w'’-]+\s+){0,3}?[\w'’-]+(?:\s+of\s+[\w'’-]+)?)(?=\s*(?:$|[,.;:!?]|\b(?:and|who|while|with|at|in|on|by|near|next|beside|before|behind|under|from|without|sits?|rests?|lies?|kneels?|stands?|leans?|waits?)\b))", re.I)
STILL = re.compile(r"\b(?:sit|rest|l[iy]|kneel|sleep|stand|lean|hang|wait|weep|cr[iy])(?:e?s|ing|e)?\b", re.I)  # what one does while one begs
GROWLS = re.compile(r"\b(?:dogs?|hounds?|wol(?:f|ves)|cats?|rats?|bears?|lions?|tigers?|panthers?|boars?|foxes|fox|badgers?|beasts?|creatures?|monsters?|worgs?|hyenas?)\b", re.I)  # all others find words for it
BEAST = re.compile(r"\b(?:camels?|dromedar(?:y|ies)|mules?|donkeys?|scorpions?|dogs?|hounds?|mastiffs?|pupp(?:y|ies)|wol(?:f|ves)|cats?|tomcats?|kittens?|rats?|bears?|lions?|tigers?|panthers?|boars?|fox(?:es)?|badgers?|ferrets?|horses?|pon(?:y|ies)|ox(?:en)?|cows?|deer|sheep|lambs?|rams?|ewes?|goats?|pigs?|piglets?|sows?|"
                   r"(?:bull)?frogs?|toads?|octopus(?:es)?|krakens?|spiders?|snakes?|crabs?|turtles?|lizards?|beetles?|bats?|squirrels?|rabbits?|hares?|mouse|mice|monkeys?|swans?|(?:sea)?gulls?|"
                   r"hens?|chickens?|roosters?|ravens?|crows?|owls?|hawks?|falcons?|eagles?|parrots?|pigeons?|doves?|geese|goose|ducks?|penguins?)(?![\w'’-])", re.I)  # no chair is for them
AWAY = re.compile(r"\b(?:stand|wait|sit|watch|keep|linger|lurk)(?:e?s|ing)?\s+(?P<how>(?:a little |far |well )?(?:apart|aside|off to (?:the|one) side|at a distance|away)(?: from (?:the |all (?:the )?)?(?:others?|rest|crowd|guests|party))?|(?:all )?(?:alone|by (?:himself|herself|itself|themselves)) in (?:a|the) (?:(?:dark|far|quiet|shady|darkest|farthest) )?corner|(?:all )?(?:alone|by (?:himself|herself|itself|themselves)))(?=\s*(?:$|[,.;:]|\b(?:and|with|in|who|at|by|beside|near|on|behind|under)\b))", re.I)
SEAT = r"(?:bench|chair|armchair|stool|pew|couch|throne)(?:e?s)?"

TIED = re.compile(r"\b(?P<one>(?:is|are|stands?|sits?|lies?|waits?)\s+(?:(?:there|firmly|tightly|loosely)\s+)?)(?:tied|tethered|hitched|roped|bound|chained|shackled)(?:\s+up)?(?P<to>\s+(?:to|onto)(?=\s+(?:the|an?|his|her|their|its|one)\b))?(?![\w'’-]|\s+(?:to|by|for|in)\b)", re.I)


TOY = r"with\s+(?:an?|the|his|her|its|some)\s+(?:[\w'’-]+\s+)??(?:balls?\s+of\s+\w+|balls?|quills?|feathers?|yarn|wool|strings?|bones?|sticks?|mouse|mice|tail|leaf|leaves|toys?|ropes?|dolls?)"
PLAYS = re.compile(rf"\bplay(?P<ends>s?)\b(?:\s+{TOY}\b|(?!\s+(?:dead|with|cards?|dice|chess|hide|tag|catch|ball|leapfrog|(?:the|an?|some|on|his|her)\b)))", re.I)  # a dog that plays makes no music, and a cat with a quill runs after it


def tied(text, beast):
    """ "A horse is tied to a post" as "stands beside a post", and "a captive is tied to a stake" as "is tied up beside a stake": where they are is what one sees of it"""
    def said(hit):
        many = re.match(r"(?:are|stand|sit|lie|wait)\s", hit["one"], re.I)
        return ((re.match(r"(?:stands?|sits?|lies?|waits?)\b", hit["one"], re.I) or [f"stand{'' if many else 's'}"])[0] if beast else f"{'are' if many else 'is'} tied up") + (" beside" if hit["to"] else "")
    return TIED.sub(said, PLAYS.sub(lambda hit: f"run{hit['ends']} around", text) if beast else text)


def shaded(text):
    """ "In the shade of the sunshade" is under it, and beside a wall. "In the shade" of nothing is below a wall, too: there is always one"""
    text = re.sub(r"\bin\s+(?:the|some)\s+shade\b(?!\s+of\b)", "beside the wall", text, flags=re.I)
    return re.sub(r"\bin\s+the\s+(?:shade|shadow)s?\s+of\b(?P<beside>(?=\s+(?:[\w'’-]+\s+){0,2}?(?:walls?|houses?|towers?|inns?|temples?|gates?|rocks?|cliffs?|statues?|wagons?|carts?)\b))?", lambda hit: "under" if hit["beside"] is None else "beside", text, flags=re.I)


OF_THE_ROAD = rf"(?:right |just )?in the (?:middle|cent(?:er|re)) of(?=\s+(?:the|an?|its)\s+(?:[\w-]+\s+)?{PATHS})"  # who lies there lies on it, and nobody looks for the middle of a room


def sided(text):
    """ "To the left stands a guard" is said as "on the left", there the word before is one of WHERE, and "to the left of the throne" as "beside the throne" """
    text = re.sub(rf"\b{OF_THE_ROAD}\b", "on", text, flags=re.I)
    text = re.sub(rf"\b{furniture.NEXT_TO}\b", lambda hit: "Beside" if hit[0][0] in "TOA" else "beside", text, flags=re.I)
    text = re.sub(rf"\bcorner\s+(?:on|to|at)\s+the\s+{furniture.SIDE}", r"\g<side> corner", text, flags=re.I)
    text = re.sub(r"\bat\s+((?:the|an?|his|her|their)\s+(?:[\w-]+\s+)?[\w-]+?)(?:['’]s|(?<=s)['’])\s+(?:feet|side)\b", r"beside \1", text, flags=re.I)  # "a jester at the king's feet"
    return re.sub(rf"\b{furniture.TO_A_SIDE}", lambda hit: "On" if hit[0][0] == "T" else "on", text, flags=re.I)


FAMILY = re.compile(r"\b(?:sons?|daughters?|child(?:ren)?|bab(?:y|ies)|mothers?|fathers?|brothers?|sisters?|wi(?:fe|ves)|husbands?|uncles?|aunts?|nephews?|nieces?|grand\w+|pupils?|apprentices?|m[ae]n|wom[ae]n)$", re.I)


def low_names(names):
    return {str(name).lower() for name in names}


IN_WORDS = re.compile(r"(?:(?:an?|the|his|her|their|some|last|new|secret|clear|good)\s+)*(?:orders?|commands?|instructions?|directions?|advice|warnings?|lessons?)$", re.I)  # what is given by speaking, so nobody holds it out
ON_THE_WAY = re.compile(r"\b(?:messengers?|couriers?|envoys?|heralds?|scouts?|riders?|runners?|recruits?|lieutenants?|sergeants?)$", re.I)


def given_to(text, start=0):
    """[a hit of whereto.GIVEN_TO] where it is somebody who gets it: "brings wine to the king", and not "brings water to the kitchen" """
    return [hit for hit in whereto.GIVEN_TO.finditer(text, start) if (whom := hit["whom"] or hit["whom2"]) and (FAMILY.search(whom) or trade_of(whom) or ON_THE_WAY.search(whom) or IN_WORDS.match(hit["what"] or hit["what2"]))]


def understood(sentence, names=(), speech=True, here=()):
    """-> (the sentence without all that, Doing). names: of what stands in the area, which can be meant as well. speech: also take what it says, in quotes or between stars. here: words for buildings
    that do stand there: "a beggar at the inn" may mean no more than whose beggar it is"""
    names = [*names, *(hit[1] for name in names if (hit := re.search(r"\bon an? (spit)$", str(name), re.I)))]  # they sit around the spit, and it is called Boar on a Spit
    sentence = FIGHTS.sub(r"\g<does>", over_it(whereto.arrives(str(sentence))))
    sentence = tied(shaded(str(sentence)), is_beast(TIED.split(str(sentence), maxsplit=1)[0]))
    sentence = mimes.written(sentence, has_a_movement, covered) if speech else sentence
    text, says, huddle = HELD.sub(r"\g<arms>\g<does>", timely(there_and_back(with_its_edge(INTO.sub(r"\g<looks> at ", sided(str(sentence))))))), [], False  # "he stands at the fire with a crossbow": it is in his hands, and nobody he stands with
    text, dead = lying_dead(KEYS.sub(r"\1 at the \2", text))
    if speech:
        says += [hit.strip() for hit in re.findall(r"\*[^*]+\*", text) if hit.strip("* ")]
        text = re.sub(rf"{LINK}\*[^*]+\*", " ", text)
        heard = rf"{LINK}\b(?:says?|saying|mutters?|muttering|shouts?|shouting|calls? out|calling out|whispers?|yells?|yelling|cries|sings?|singing|tells? (?:them|him|her|everybody|everyone))\b[\s:,]*({QUOTE}(?:(?:\s*(?:,|and|or|then)\s*)+{QUOTE})*)"
        for hit in re.finditer(heard, text, re.I):
            says += [one.strip('"“” ') for one in re.findall(QUOTE, hit[1])]
        text = re.sub(heard, " ", text, flags=re.I)
    if over := QUARRELS.search(covered(text)):  # two beggars, each with a line of small talk, stood 20 m apart
        huddle, beast = True, GROWLS.search(text[:over.start()])
        what, many = over["what"], furniture.one_of(over["what"]) != over["what"] and " of " not in over["what"]
        says += ["*growls*"] if beast else [f"The {what} {'are' if many else 'is'} mine!", "I saw it first!" if not many else "I saw them first!", "Let go!"] if not says else []
        text = f"{text[:over.start()].rstrip(' ,') if beast else text[:over.start()] + ('argues' if over['ending'] in ('s', 'es') else 'arguing' if over['ending'] == 'ing' else 'argue')} {text[over.end():].lstrip()}"
    told, given = whereto.TOLD_TO.search(covered(text)), next(iter(given_to(covered(text))), None)
    by_noun = lambda whom: re.sub(rf"^(?P<first>[\w'’-]+\s+)(?:{whereto.HOW})\s+", r"\g<first>", whom, flags=re.I)  # nobody is called "young", and that was who a "young messenger" was looked for as
    if told:  # one talks to them, whichever of the two comes first
        whom, ends = by_noun(told["whom"] or told["whom2"]), "ing" if told["does"].lower().endswith("ing") else "s" if told["does"].lower().endswith("s") else ""
        says += [] if says else ["*turns a page*"] if told["does"].lower().startswith("read") else ["Once upon a time..."] if re.search(r"stor|tale|legend|fable", told["what"] or told["what2"], re.I) else []
        text = f"{text[:told.start()]}talk{ends} to {whom}{text[told.end():]}"
    elif given:  # one stands with them and holds it out, for no hand of the game takes anything
        what, does = given["what"] or given["what2"], given["does"].lower()
        says += [] if says else ["You have your orders. Be quick, and trust nobody on the way!"] if IN_WORDS.match(what) else ["Listen closely, I will show you once more."] if does.startswith("teach") else ["Look there!"] if does.startswith("show") else [f"*holds out {what}*"]
        text = f"{text[:given.start()]}talk{'ing' if does.endswith('ing') else 's' if does.endswith('s') else ''} to {by_noun(given['whom'] or given['whom2'])}{text[given.end():]}"
    if asks := BEGS.search(covered(text)):  # "sits in the cage and begs for water": the game's beggars only hold out a hand
        what = re.sub(r"^(?:his|her|their|its)\b", "my", asks["what"], flags=re.I)
        says += [] if says else ["*whimpers*"] if GROWLS.search(text[:asks.start()]) else ["Please, spare my life!", "I beg you, let me live!"] if re.fullmatch(r"my li(?:fe|ves)", what, re.I) else [f"Please... {what}!", f"I beg you: {what}!"]
        front, rest = text[:asks.start()], text[asks.end():]
        other = STILL.search(front) or STILL.match(re.sub(r"^\W*(?:and\s+)?", "", rest))
        text = f"{re.sub(r'(?:[ ,]|[ ,]and)+$', '', front, flags=re.I)}{rest}" if other and STILL.search(front) else f"{front}{re.sub(rf'^{LINK}', '', rest, flags=re.I)}" if other else f"{front}{'begging' if asks['begs'].lower() == 'beg' else asks['begs']}{rest}"
    for line, said in GESTURES.items():
        hit = re.search(rf"{LINK}(?<![\w'-])(?P<it>{said})(?![\w'-])", covered(text), re.I)
        if hit and not re.search(A_NOUN, text[:hit.start("it")], re.I):  # "she watches the waves"
            says.append(line.format(re.sub(r"^point\b", "points", hit["it"])))
            text = f"{text[:hit.start()].rstrip(' ,')}{', ' if re.match(rf'{LINK}[a-z]', text[hit.end():]) and hit.start() else ' '}{text[hit.end():].lstrip(' ,')}"
    if hit := next(furniture.books_held(covered(text)), None):  # a hand of the game holds no book, but who reads turns a page
        says.append("*turns a page*")
        text = f"{text[:hit.start()]}{'reads' if hit['holds'] else ''}{text[hit.end():]}"
    if row := IN_A_ROW.search(covered(text)):  # side by side at one place, and not each at another wall
        hit = row
        huddle, text = True, text[:hit.start()] + text[hit.end():]
    circle = "" if not (hit := IN_A_CIRCLE.search(covered(text))) else "half" if hit["half"] else "whole"
    if hit := re.search(TOGETHER, covered(text), re.I):
        huddle, text = True, text[:hit.start()].rstrip(" ,") + " " + text[hit.end():]
    if away := AWAY.search(covered(text)):  # "stands apart": a place of its own, away from all others
        text = f"{text[:away.start('how')].rstrip()}{text[away.end():]}"
    # only what the sentence can mean: with the names of all that stands in the area the patterns were others after each thing, and to build them took most of the time
    text = re.sub(rf"\b((?:sleep|snor|l[iy]|sit|sway)\w*)\s+(drunk)\s+(?=(?:{WHERE})\b)", r"\2 \1 ", text, flags=re.I)  # "sleeps drunk behind the barrels": who that is, what they do, and where
    low = text.lower()
    names = [way for name in names for way in whereto.ways_to_say(name)]
    place, acts = named([name for name in names if all(word in low for word in str(name).lower().split())]), []  # [(do, how, what, to, stations, time)]
    adjective = re.match(rf"((?:[^:]*:)?\W*(?:(?:an?|the|some|\w+)\s+){{0,3}}?)({BEFORE_NOUN})\s+(?!(?:{WHERE}|with|to|and|for|the|an?|his|her|from|between|about|together|there)\b)(?=[a-z])", covered(text), re.I)
    if adjective and not re.search(r"\b(?:is|are|who|and|with|in)\s+$", adjective[1], re.I):
        acts.append((next((do for do, said in VERBS.items() if re.fullmatch(said, adjective[2], re.I)), "sway") if adjective[2].lower() not in ("working", "reading") else adjective[2].lower().removesuffix("ing"), "", "", "", (), ""))
        text = text[:adjective.start(2)] + text[adjective.end():]
    noun = rf"{SMALL}(?:(?!(?:{WHERE}|through|across|between|from|with|to|about|and|then|via|of|for)\b)[\w'-]+\s+){{0,2}}?{place}\b"
    any_, further = rf"(?:{noun}|{ANY_STOP})", rf"(?:{noun}|(?!an?\b){ANY_STOP})"  # who walks "from the mill to the inn" says of both that they are places
    whom = rf"(?:each ?other|one another|{SMALL}(?!(?:an?|the)\b)[\w'-]+)"
    several = SEVERAL if ARE_SEVERAL.match(text) else {}
    verb = re.compile(rf"(?:(?P<first>{DAY}|{NIGHT})[\s,]*)?{LINK}(?:(?P<early>{DAY}|{NIGHT})[\s,]*)?\b(?:(?:{OFTEN})\s+)?"
                      rf"(?:{'|'.join(f'(?P<{do}>{said}{chr(124) + several[do] if do in several else str()})' for do, said in VERBS.items())})(?!\w)", re.I)
    more, roams = (functools.cache(lambda stop=stop, then=then, there=there: re.compile(rf"\s*,?\s*(?:(?P<time>{DAY}|{NIGHT})|(?P<route>(?:between|from)\s+(?P<a>{stop})(?P<rest>(?:\s*(?:,|and|to|via|then)\s*)+{stop}(?:(?:\s*(?:,|and|to|via|then)\s*)+{then})*))|(?P<often>{OFTEN})(?!\s+(?:{place})\b)"
                              rf"|(?P<how>{WHERE}|through|across)\s+{OF_THE_BODY}(?P<what>{there})|(?:with|to|(?P<foe>against))\s+(?P<to>{whom})|(?:about|over)\s+(?P<topic>(?:the |his |her |their |an? )?[\w'-]+(?: of (?:the |his |her |their |an? )?[\w'-]+)?))(?![\w'-])", re.I))  # only made if it is asked: with thirty thousand letters each takes a while
                   for stop, then, there in ((noun, noun, noun), (any_, further, rf"(?:{noun}|{SMALL}{VILLAGE})")))  # the second one for whoever walks
    direct = lambda: re.compile(rf"\s+(?P<what>{noun})(?!\w)|\s+(?P<to>(?:the|his|her|their)\s+[\w'-]+)(?!\w)", re.I)
    round_ = lambda: re.compile(rf"\s+(?P<what>{noun}|{SMALL}{VILLAGE})(?!\w)", re.I)
    start = 0
    while hit := verb.search(covered(text), start):
        do, end, how, what, to, stations = hit.lastgroup, hit.end(), "", "", "", ()
        do = next(name for name in VERBS if hit[name])
        if re.search(A_NOUN, text[:hit.start(do)], re.I) or hit[do].split()[0].lower().endswith("s") and re.match(SO_MANY, text[:hit.start(do)], re.I):
            start = end
            continue
        if do in several and re.fullmatch(several[do], hit[do], re.I) and (not GOES_ON.search(text[:hit.start(do)]) or re.search(r"\bwith\b[^,]*$", text[:hit.start(do)], re.I)):  # "guests with bread and drink"
            start = end
            continue
        if do == "sleep" and re.fullmatch(r"l(?:ies?|ying)\b.*", hit[do], re.I) and (re.search(r"\b(?:dead|slain|killed|corpses?|bod(?:y|ies))\b", text, re.I)
                                                                                 or re.search(r"\bwith\b[^,]*\b(?:that|which)\s+$", text[:hit.start(do)], re.I)):  # nobody who snores, and "with a key that lies on the table"
            start = end
            continue
        time = "night" if re.fullmatch(NIGHT, hit["first"] or hit["early"] or "", re.I) else "day" if hit["first"] or hit["early"] else ""
        if do == "read" and (goal := re.compile(rf"\s+{SMALL}(?:(?!in\b|at\b)[\w'-]+\s+){{0,2}}?(?:books?|scrolls?|letters?|maps?|tomes?|poems?)\b", re.I).match(covered(text), end)):
            end = goal.end()
        if do in ("guard", "patrol", "sweep", "work", "drink", "read", "play") and (goal := (round_ if do == "patrol" else direct)().match(covered(text), end)) and not (do in ("drink", "read", "play") and not goal["what"]):
            what, to, end = shorter(goal["what"]), "" if do == "patrol" else shorter(goal["to"]), goal.end()
            how = "at" if what else ""
        while tail := (roams if do == "patrol" else more)().match(covered(text), end):
            if tail["to"] and do == "spar" and re.match(rf"\s*(?:with|against)\s+(?:[\w'-]+\s+){{0,3}}?(?:{BLADES})\b", covered(text)[end:], re.I):  # with these, and not against them
                break
            if tail["to"] and (do not in (*BESIDES, "dance", "spar", "guard", "patrol", "sit", "stand", "play") or tail["foe"] and do != "spar") or tail["topic"] and do != "talk":
                break
            if tail["time"]:
                if time and hit["first"]:  # "by day ..., at night ...": that begins the next one
                    break
                if re.match(rf"\s*,?\s*(?:{DAY}|{NIGHT}){LINK}(?:{'|'.join(VERBS.values())})\b", covered(text)[end:], re.I) and "," in text[end:tail.start("time")]:
                    break
                time = "night" if re.fullmatch(NIGHT, tail["time"], re.I) else "day"
            elif tail["route"]:
                stations = tuple(shorter(one) for one in re.split(r"\s*(?:,|\b(?:and|to|via|then)\b)\s*", tail["route"].partition(" ")[2]) if one.strip())
                stations = stations[:1] if len(set(stations)) == 1 else stations
            elif tail["what"] and do == "spar" and tail["how"].lower() == "against" and not to:  # somebody whose name is known there
                to = shorter(tail["what"])
            elif tail["what"]:
                if what:
                    break
                how, what = tail["how"].lower(), shorter(tail["what"])
            elif tail["to"]:
                to = shorter(tail["to"])
            end = tail.end()
        if do == "patrol" and (back := re.compile(r"\s*,?\s*(?:and\s+)?(?:then\s+)?(?:back(?:\s+(?:again|and forth))?|return(?:s|ing)?)(?!\s+(?:to|from)\b)(?![\w'-])", re.I).match(covered(text), end)):  # "from the quay to the inn and back": they come back in any case
            end = back.end()
        if do == "patrol" and not stations and len(roomsense.numbers(what)) > 1:  # "patrols each chamber"
            how, what, stations = "", "", (what,)
        acts.append((do, how, what, to, tuple(one for said in stations for one in ([f"room {n}" for n in roomsense.numbers(said)] or [said])), time))
        before, after = text[:hit.start()], text[end:]
        joint = ", " if before.strip() and re.match(r"\s*[^\s,.;:]", after) and not re.match(r"\s*(?:with|in|wearing|holding|and|who)\b", after) else " "
        text, start = before.rstrip(" ,;") + joint + after.lstrip(" ,;"), len(before.rstrip(" ,;"))
    if not acts or all(act[0] in (*BESIDES, "stand") and not act[2] for act in acts):  # "two guards at the door"
        called = "".join(f"{re.escape(name)}|" for name in map(str, names) if name.lower() in low and re.search(rf"\s(?:{ROOMS})$", name, re.I))  # "a merchant behind the Toy Stall", which stands there under that name
        if hit := re.search(rf"\s*,?\s*\b(?P<how>{WHERE})\s+{OF_THE_BODY}(?P<what>{SMALL}(?:{called}(?P<thing>{'|'.join(said for role, said in furniture.CALLED.items() if role in ('throne', 'altar', 'bar', 'fireplace', 'stove', 'forge', 'anvil', 'counter', 'campfire'))})|{ROOMS}|{WATER}|{WOODS}|{PATHS}|{whereto.GREEN}|bridges?{''.join(f'|{re.escape(word)}' for word in here)}))(?!\w)", covered(text), re.I):
            how, before = hit["how"].lower(), text[:hit.start()]
            lies = hit["thing"] and how in ("on", "in", "inside", "along", "against") and re.search(  # "with a hammer on the anvil": it lies there. "In a red cloak on the throne", "with a sword at the door": that is where somebody is
                r"\b(?:an?|his|her|its|their|with) [\w ]*(?:chain|sword|staff|axe|shield|hammer)s?$|\bwith (?:(?!in\b|wearing\b)[\w'-]+ )*(?:belt|robe|cloak|dress)s?$", before, re.I)
            if how not in ("next to", "close to", "over") and not lies and not re.search(r"\b(?:an?|his|her|its|their|with) [\w ]*(?:tattoo|picture)s?$", before, re.I):
                acts.append(("", how, shorter(hit["what"]), "", (), ""))
                text = before + " " + text[hit.end():]
        elif (hit := re.search(rf"\s*,?\s*\b(?P<how>beside|behind|before|in front of)\s+(?P<what>{SMALL}(?:[\w-]+\s+)?[\w-]+)(?=\s*(?:$|[,.;]|\b(?:and|with|in|at)\b))", covered(text), re.I)) and (FAMILY.search(hit["what"]) or trade_of(hit["what"]) or shorter(hit["what"]) in low_names(names)):
            acts.append(("", hit["how"].lower(), shorter(hit["what"]), "", (), ""))  # "a jester beside the king"
            text = text[:hit.start()] + " " + text[hit.end():]
    text = re.sub(r"\s+([,.;:])", r"\1", " ".join(text.split()))
    text = re.sub(r"(?:[\s,;]+(?:and|who|that|which|while|then|also|he|she|they|is|are))+[\s,;.]*$|[\s,;]+$", "", re.sub(r"^[\s,;]+", "", re.sub(r",\s*(?=[,.])", "", text)))
    does = settled(acts, says, huddle)._replace(row=bool(row), circle=circle)
    if dead:
        return text, does._replace(day=(does.day or Act("sleep"))._replace(do="sleep", dead=True), night=None, says=(), also=())
    if away and does.day and not does.day.what and not does.day.stations:
        does = does._replace(day=does.day._replace(how=APART))
    if (told or given) and does.day and does.day.do == "talk" and does.day.to and not does.day.what:  # right beside them: as people talk across a hall, the wine stayed six meters away from the king
        does = does._replace(day=does.day._replace(how="beside", what=does.day.to))
    if does.day and does.day.do == "sit" and re.fullmatch(FLAT, does.day.what):  # no chair is brought to who sits on a rug
        does = does._replace(day=does.day._replace(do="rest"))
    if does.day and does.day.do == "sleep" and re.fullmatch(SEAT, does.day.what):  # who falls asleep on a bench sits there: lying down they would be on the ground beside it
        does = does._replace(day=does.day._replace(do="sit"), says=(*does.says, "*snores*"))
    return text, does


@functools.cache
def _movements():
    either = lambda those: re.compile(rf"(?:{'|'.join(f'(?P<{do}>{said})' for do, said in those)})(?![\w'-])", re.I)
    return either([*VERBS.items(), *((f"line{n}", said) for n, said in enumerate(GESTURES.values()))]), either(SEVERAL.items())


def has_a_movement(text, one):
    """The word of the movement by which the game shows what these words of mimes.py say: "work" for "pours wine", and "" for "pours hot cider from a kettle". A line of GESTURES is "line3" """
    single, several = _movements()
    hit = single.match(text, one.start) or one.many and several.match(text, one.start)
    return next((name for name, said in hit.groupdict().items() if said), "") if hit else ""


def lying_dead(text):
    """-> (the sentence as if they slept, whether they are dead): "the king is dead", "a slain guard at the gate". Somebody dead who sits or walks stays as it was said, and so does a ghost"""
    if UNDEAD.search(text):
        return text, False
    if hit := LIES_DEAD.search(covered(text)):
        return f"{text[:hit.start()]}{'sleeps' if hit['one'] else 'sleep'}{text[hit.end():]}", True
    if (hit := A_DEAD.match(text)) and not any(re.search(rf"\b(?:{said})(?!\w)", text[hit.end():], re.I) for do, said in VERBS.items() if do != "sleep"):
        return text[:hit.end("before")] + text[hit.end():], True
    return text, False


def shore(words, named):
    """Whether these words mean the edge of the water: a pier that stands there as a thing is one, and "the water" is never the smith's trough of water. named: [(name, x, y)]"""
    return bool(words and re.fullmatch(WATER, words) and (words.startswith("water") or not any(whereto.fits(words, name) for name, *_ in named)))


def timely(text):
    """ "At night Tobin sleeps in the hut" said as "Tobin at night sleeps in the hut": the time belongs to the deed, and it is looked for beside it"""
    if not (hit := re.match(rf"\s*(?P<time>{DAY}|{NIGHT})\s*,?\s+(?=\w)", text, re.I)):
        return text
    rest = text[hit.end():]
    deed = re.search(rf"\b(?:{'|'.join(VERBS.values())})(?!\w)", rest, re.I)
    return f"{rest[:deed.start()]}{hit['time'].lower()} {rest[deed.start():]}" if deed and re.search(r"\w", rest[:deed.start()]) else text


def wooded(words, named):
    """Whether these words mean the trees that the ground shows, and none that stands there as a thing. named: see shore()"""
    return bool(words and re.search(rf"^the {WOODS}$", f"the {words}") and not any(whereto.fits(words, name) for name, *_ in named))


def by_a_road(words, named):
    """Whether these words mean a road that the ground shows. named: see shore()"""
    return bool(words and re.fullmatch(f"{A_WAY}{PATHS}", words, re.I) and not any(whereto.fits(words, name) for name, *_ in named))


def is_ground(words):
    """Whether these words name a spot that the ground or the room shows, and no thing: the end of a hall, a path, the edge of the wood, the shore"""
    low = with_its_edge(str(words or "").lower())
    return bool(re.fullmatch(rf"(?:(?:the|its) )?(?:(?:far |other )?(?:end|head)|{A_WAY}{PATHS}|{A_WAY}{WATER})", low) or low and re.search(rf"^the {WOODS}$", f"the {low}"))


def shorter(words, small=True):
    if re.fullmatch(r"\s*(?:each ?other|one another)\s*", str(words or ""), re.I):
        return "each other"
    short = re.sub(rf"^\s*{SMALL}", "", str(words or ""), flags=re.I).strip()
    return short.lower() if small else short


def settled(acts, says=(), huddle=False):
    """One act for the day and one for the night out of all that was said"""
    rank = lambda act: ORDER.index(act[0]) if act[0] in ORDER else 99
    def first(those):
        if not those:
            return None
        do, how, what, to, stations, _ = min(those, key=rank)
        for other in those:  # "stands behind the bar and talks", "talks with the guests at the table"
            how, what = (how, what) if what or stations else other[1:3]
        to = to or next((other[3] for other in those if other[3]), "")
        return Act(do, how, what, to, stations)
    night = [act for act in acts if act[5] == "night"]
    day = [act for act in acts if act[5] != "night"]
    if not night and (bed := next((act for act in acts if act[0] == "sleep" and act[2]), None)) and any(act[0] != "sleep" and (act[4] or act[2] not in ("", bed[2])) for act in acts):  # "sleeps in the hut and works in the mine"
        night, day = [bed], [act for act in day if act is not bed]
    if not day and all(act[0] in ("", "stand") for act in night):  # "a ghost stands at the grave at night": that is all it ever does
        day, night = night, []
    main = first(day)
    besides = tuple(dict.fromkeys(act[0] for act in acts if act[0] in BESIDES and not (main and act[0] == main.do)))
    return Doing(main, first(night), tuple(dict.fromkeys(says)), besides, huddle)


# ---- by trade --------------------------------------------------------------------------------------
# The first one whose word comes first in the sentence, before "with", "of", "in" and the like, is it
TRADES = {
    "couple": r"brides?|(?:bride)?grooms?|newly-?weds",
    "witness": r"bridesmaids?|groomsm[ae]n|best m[ae]n|maids? of honou?r|ring bearers?|flower girls?",
    "consort": r"queens?(?= consort)|consorts?|princess(?:es)?|princes?|(?:king|lord|emperor)'?s (?:wife|son|daughter)|heirs?|crown prince(?:ss)?",
    "ruler": r"kings?|queens?|emperors?|empress(?:es)?|monarchs?|sultans?|warlords?|overlords?|high lords?|regents?|chieftains?",
    "guard": r"(?:[\w]+ )?guards?(?:m[ae]n|wom[ae]n)?|knights?|soldiers?|sentr(?:y|ies)|sentinels?|watchm[ae]n|gatekeepers?|bodyguards?|jailers?|paladins?|militia(?:m[ae]n)?|captains?|commanders?|lieutenants?|sergeants?|men[- ]at[- ]arms|mercenar(?:y|ies)",
    "cook": r"cooks?|chefs?|bakers?|kitchen (?:maids?|boys?)",
    "servant": r"servants?|butlers?|maids?|maidens?|stewards?|pages?|squires?|waiters?|waitress(?:es)?|barmaids?|footm[ae]n|slaves?|chamberlains?|handmaids?|attendants?|cupbearers?",
    "jester": r"(?:court )?jesters?|fools?|clowns?|acrobats?|dancers?|jugglers?|performers?|entertainers?|tumblers?",
    "bard": r"bards?|minstrels?|musicians?|singers?|troubadours?|harpists?|lut(?:en)?ists?|flutists?|drummers?|fiddlers?|violinists?|pipers?|(?:flute|lute|harp|drum|pipe|fiddle|violin|horn|bagpipe)[- ]?players?",
    "innkeeper": r"inn-?keepers?|bartenders?|barkeep(?:er)?s?|tavern ?keepers?|landlords?",
    "smith": r"(?:black|gold|silver|weapon|sword)?smiths?|armou?rers?",
    "priest": r"(?:high )?priest(?:ess(?:es)?|s)?|clerics?|bishops?|preachers?|acolytes?|druids?|shamans?",
    "worshipper": r"worshipp?ers?|pilgrims?|nuns?|monks?|cultists?|believers?|faithful",
    "prisoner": r"prisoners?|captives?|inmates?|convicts?",
    "beggar": r"beggars?|vagrants?|vagabonds?|lepers?|urchins?",
    "merchant": r"merchants?|traders?|shopkeepers?|vendors?|peddlers?|sellers?|fishmongers?|grocers?",
    "scholar": r"scholars?|scribes?|librarians?|sages?|clerks?|wizards?|mages?|students?|teachers?|alchemists?",
    "child": r"child(?:ren)?|kids?|(?:little |small |young )?(?:boys?|girls?)|orphans?",
    "drunk": r"drunk(?:ard)?s?(?=\s*(?:$|,))",
    "pet": r"dogs?|hounds?|cats?|pupp(?:y|ies)|kittens?|mastiffs?",
    "farmer": r"farmers?|peasants?|gardeners?|shepherds?|stable ?(?:hands?|boys?)|workers?|labou?rers?|miners?|lumberjacks?|woodcutters?|carpenters?|sailors?|fisherm[ae]n",
    "guest": r"guests?|nobles?(?:m[ae]n|wom[ae]n)?|lords?|lad(?:y|ies)|patrons?|courtiers?|dukes?|duchess(?:es)?|barons?|baroness(?:es)?|counts?|countess(?:es)?|advis[oe]rs?|counsell?ors?|ministers?|ambassadors?|diners?|drinkers?|drunk(?:ard)?s?|customers?|"
             r"travell?ers?|aristocrats?|merrymakers?|villagers?|commoners?|townsfolk|townspeople|citizens?|locals?|friends?|adventurers?|"
             r"(?:some |many |young |old |poor |rich |ordinary |simple )?(?:people|folks?)|inhabitants?|residents?|dwellers?|bystanders?|onlookers?|passers-?by|neighbou?rs?|refugees?|visitors?|spectators?|settlers?|strangers?",
}


def is_beast(sentence):
    """Whether it is an animal: "a stray cat sits next to the innkeeper", "Rag: a dog". "Odo Fox: a guard" is none, nor is "a man with a dog\""""
    said = re.sub(r"^[^:\"“]{0,40}:\s*", "", str(sentence))
    head = re.split(rf"[.;,]|\b(?:with|in|on|at|by|near|next|who|that|from|around|behind|beside|before|sits?|sitting|plays?|playing|runs?|running|barks?|sleeps?|sleeping|lies|lying|stands?|and|of)\b", said, flags=re.I)[0].split()
    return bool(head and BEAST.fullmatch(head[-1]))


def trade_of(sentence, ruled=False):
    """Which trade, or "" for everybody else. ruled: there is a ruler already, so a queen sits beside him"""
    text = re.sub(rf"^[^:\"“]{{0,40}}:\s*", "", str(sentence)).lower()
    head = re.split(r"[.;]|\b(?:with|in|on|at|by|near|next|who|that|wearing|holding|whose|from|around|behind|beside|before)\b", text)[0]
    found = [(hit.start(), -len(hit[0]), trade) for trade, said in TRADES.items() if (hit := re.search(rf"\b(?:{said})(?![\w'])", head))]
    if not found and (name := re.match(r"\s*([^:\"“]{0,40}):", str(sentence))):  # "Servant Jane: a woman in blue" says it in the name
        return trade_of(name[1], ruled)
    trade = min(found)[2] if found else ""
    return "consort" if ruled and trade == "ruler" and re.search(r"\b(?:queens?|empress(?:es)?)\b", head) else trade


USUAL = {"ruler": Act("sit"), "consort": Act("sit"), "guest": Act("sit"), "guard": Act("guard"), "servant": Act("stand"), "cook": Act("work"), "jester": Act("dance"), "bard": Act("play"), "innkeeper": Act("stand"), "smith": Act("work"),
         "priest": Act("stand"), "worshipper": Act("pray"), "prisoner": Act("rest"), "beggar": Act("beg"), "merchant": Act("stand"), "scholar": Act("read"), "child": Act("cheer"), "farmer": Act("work"),
         "couple": Act("stand"), "witness": Act("stand"), "drunk": Act("sway")}
TALKERS = ("ruler", "consort", "guest", "innkeeper", "merchant", "jester", "drunk")  # who says something without being told to
SOUNDS = {"smith": ("as_cv_smithhamr", 3), "bard": ("as_cv_lute1", 0), "farmer": ("", 0)}
LINES = {
    "ruler": ("Drink, my friends! Tonight nobody speaks of war.", "Tell me, how does the harvest look?", "*raises a cup*", "I have heard worse counsel from better men.", "*laughs*", "The roads must be safe before winter."),
    "consort": ("You have hardly touched your plate, my dear.", "*smiles at the guests*", "The musicians were better last year.", "*sips the wine*", "Be kind to them. They rode for three days."),
    "guest": ("Have you tried the roast? Magnificent.", "*laughs*", "They say the northern pass is closed again.", "To the health of our host!", "*raises a cup*", "My cousin swears he saw a dragon. He swears a lot.", "And then the horse sat down. In the river!", "*chuckles*",
              "No, no, it was the other brother who inherited.", "More wine, if you please!", "Is it true what they say about the old tower?", "*leans over and whispers*"),
    "common": ("Did you hear? Another wagon was robbed.", "*laughs*", "My back says that rain is coming.", "One more, then I really go home.", "*raises a mug*", "You still owe me for the last round!", "He sold the cow and kept the bell. The bell!", "*scratches the head*", "Prices like these? Robbery."),
    "guard": ("Move along.", "Keep your weapons sheathed.", "*salutes*", "All quiet here."),
    "servant": ("*bows*", "Is there anything else, my lord?", "Mind the step.", "*curtsies*"),
    "jester": ("*does a cartwheel*", "Why do kings never lose at cards? Nobody tells them!", "*juggles three apples*", "A song, a dance, a coin, perchance?", "*bows*", "I would tell the one about the dragon, but it drags on!"),
    "bard": ("*tunes the lute*", "This one is about a girl from the coast.", "*hums*"),
    "innkeeper": ("What will it be?", "*wipes a mug*", "Rooms are upstairs, trouble is outside.", "The stew is fresh. Fresh enough."),
    "merchant": ("Fresh wares, fair prices!", "Look, touch, buy! In that order, please.", "*counts coins*", "For you? A special price."),
    "cook": ("More salt. Always more salt.", "*tastes the soup*", "Out of my kitchen!"),
    "smith": ("*wipes the brow*", "Good steel needs time.", "Mind the sparks."),
    "priest": ("Peace be with you.", "*murmurs a prayer*", "The light finds everyone."),
    "beggar": ("A coin, kind stranger?", "*coughs*", "Just a crust of bread..."),
    "prisoner": ("I did nothing! Almost nothing.", "*sighs*", "Is it day or night out there?"),
    "scholar": ("*turns a page*", "Fascinating. And quite wrong.", "Now where did I read that?"),
    "drunk": ("*hic*", "One more! Just one more.", "Why is the floor moving?", "*sings, badly*", "I love you all. Except him."),
    "child": ("*giggles*", "You can't catch me!", "When I grow up, I will be a knight!"),
    "farmer": ("*wipes the brow*", "The work doesn't do itself."),
}


def usual(trade):
    """What somebody of a trade does if nobody says anything"""
    return USUAL.get(trade)


def lines_for(trade, many, seed="", used=None, common=False):
    """Some lines that suit a trade, others for each. used: a set of those that somebody has already"""
    pool = list(LINES.get("common" if common and trade in ("guest", "") else trade) or LINES["common"])
    random.Random(zlib.crc32(str(seed).encode())).shuffle(pool)
    used = used if used is not None else set()
    out = sorted(pool, key=lambda line: line in used)[:many]
    used.update(out)
    return out


# ---- what has to be written ------------------------------------------------------------------------
OURS = re.compile(r"AU_(?:(?:DO|AT)(?:_N)?|SAYS|SAY_\d+|EVERY|GROUP|UP|SOUNDS?|NEXT|TALK_NEXT)")  # what applied() may write. Others keep theirs on the same people: a quest, a text for when they die, the script before one of theirs


def applied(tag, day, night=None, at="", at_night="", post=None, post_night=None, route=(), route_night=(), says=(), group="", trade="", every=15, before=None, up=0.0, goal=""):
    """-> Life. goal: the words for what it does that at, if they were said. tag: of the creature; it must be its own, for the game finds its waypoints by it. day, night: what it does, a word of ORDER each. at, at_night: the tag of the seat, thing or
    waypoint for it, "" for where it stands. post, route: {"x", "y", "z", "turn"} of its post or of the stations of its patrol. before: its fields now, whose own scripts still run"""
    before, variables, waypoints = before or {}, {"AU_DO": day}, []
    own = {str(one.get("Name")): one.get("Value") for one in before.get("VarTable") or ()}

    def walk(do, spot, stations, first, alone):
        if do == "patrol" and len(stations) > 1:
            waypoints.extend({**one, "tag": f"{first}_{tag}_{n:02}", "variables": {}} for n, one in enumerate(stations, 1))
        elif do in WALKS and (spot or stations):
            waypoints.append({**(spot or stations[0]), "tag": f"{alone}_{tag}", "variables": {"X2_L_WAYPOINT_SETFACING": 1}})
    walk(day, post, route, "WP", "POST")
    if night:
        variables |= {"AU_DO_N": night}
        if night in WALKS and day in WALKS:
            walk(night, post_night, route_night, "WN", "NIGHT")
            variables["NW_GENERIC_MASTER"] = int(own.get("NW_GENERIC_MASTER") or 0) | NIGHT_WALK
        else:
            walk(night, post_night, route_night, "WP", "POST")
    variables |= {name: value for name, value in (("AU_AT", at), ("AU_AT_N", at_night), ("AU_GROUP", group), ("AU_UP", round(float(up), 2))) if value}
    if says:
        variables |= {"AU_SAYS": len(says), "AU_EVERY": every, **{f"AU_SAY_{n}": line for n, line in enumerate(says, 1)}}
    sound, many = SOUNDS.get("bard" if "play" in (day, night) else trade, ("", 0))
    if sound and {"work", "play"} & {day, night} and not re.search(rf"\b(?:{KEYED})$", goal, re.I):  # the game has the sound of a lute, and none of an organ
        variables |= {"AU_SOUND": sound} | ({"AU_SOUNDS": many} if many else {})
    scripts, sits = {}, "sit" in (day, night)
    if set(filter(None, (day, night))) <= set(WALKS) and not says and day == (night or day) or night and {day, night} <= set(WALKS) and not says:
        variables = {name: value for name, value in variables.items() if not name.startswith("AU_")}  # the game's own script does all of it
    else:
        scripts["ScriptHeartbeat"] = "au_life"
        if sits:
            scripts["ScriptDialogue"] = "au_talk"
    for field, kept, usual_ones in (("ScriptHeartbeat", "AU_NEXT", ("nw_c2_default1", "x2_def_heartbeat")), ("ScriptDialogue", "AU_TALK_NEXT", ("nw_c2_default4", "x2_def_onconv"))):
        had = str(before.get(field) or "").lower()
        if field in scripts and had and not had.startswith("au_") and had not in usual_ones:
            variables[kept] = had
        elif field in scripts and had.startswith("au_") and own.get(kept):
            variables[kept] = str(own[kept])
    return Life(variables, scripts, waypoints, sorted(set(scripts.values())))


# ---- the scripts --------------------------------------------------------------------------------------
def own_movement(do):
    """What the variable AU_DO names if it is a movement that the module brought along, such as "move63 hammer" -> (its name in the models, what it is called), or None. The library "animations" makes them"""
    if not (hit := re.fullmatch(r"move(\d\d)(?: [\d.]+)?(?: (.*))?", str(do))):
        return None
    number = int(hit[1])
    return f"custom{number - (20 if number <= 40 else 22)}lp", hit[2] or "moves"


def script_files(names):
    """{file name: bytes} of these scripts, as they were written and as they were compiled"""
    return {file: data.replace(b"\r\n", b"\n") if file.endswith(".nss") else data for file in (f"{name}.{ending}" for name in names for ending in ("nss", "ncs")) for data in [(SCRIPTS / file).read_bytes()]}


def print_of(name):
    """The fingerprint of a source, for scripts/compiled.txt: it says from which one the .ncs was made"""
    return hashlib.sha256((SCRIPTS / f"{name}.nss").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
