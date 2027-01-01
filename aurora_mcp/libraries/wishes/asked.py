"""Who is asked for in a wish, for demands.HEARS: each somebody with their number, what is said of their looks, clothes and weapons, and who shall not be there. What they do and say is not
heard here: it stays open until a library knows it"""
import functools
import re

import cast, furniture, groups, naming, nearest, palette, people, sites, wanted, whereto, whoswho
from pasts import BEAST
from demands import ACTS, FIRST, LET_IN, NUMBER, SHADES, STANDS, WHO_IS, Demand, number, whole
from shelf import bench

BODY = r"(?:beards?|mou?staches?|hair(?:ed)?|braids?|eyes?|skin|scars?|scarred|tattoos?|wings?|tails?|horns?|bald)"
WORN = (r"(?:armou?r|chain ?mail|plate(?: mail)?|leathers?|clothe?s|clothing|outfits?|rags|dress(?:es)?|gowns?|robes?|uniforms?|tunics?|tabards?|coats?|aprons?|helmets?|helms?|hats?|hoods?|caps?|masks?|crowns?|circlets?"
        r"|cloaks?|capes?|scar(?:f|ves)|shawls?|sashes|sash|veils?|turbans?|head ?bands?|wigs?|wreaths?|garlands?|brooch(?:es)?|pendants?|glasses|spectacles|eye ?patch(?:es)?|boots|shoes|gloves|gauntlets|bracers|belts?|rings?|amulets?|necklaces?|jewel(?:le)?ry|furs?|silks?)")
HELD = cast.IN_HAND
OWN = re.compile(rf"\b(?:{BODY}|{WORN}|{HELD})\b", re.I)
OF_WHAT = re.compile(rf"\s+of\s+(?!(?:the|an?|his|her|their|its)\b)(?:(?:{SHADES}|[a-z]+(?:ed|en|ld|sh|y))\s+)?[a-z]+(?=\s*(?:[,.;:!?\n]|$)|\s+(?:and|on|in|with|who|that|around|[a-z]+s)\b)", re.I)  # "a wreath of daisies and a crook"
COLORS = re.compile(rf"{SHADES}(?:\s+and\s+{SHADES})?\b", re.I)  # "two guards in blue and gold"
FROM = re.compile(r"\s+(?:from|of)\s+(?:(?:the|an?)\s+)?[\w'’-]+(?=\s+(?:in|with|wearing|dressed|clad|holding|carrying|armed)\b)", re.I)  # "an ambassador from the desert in white"
# Trades that people.py has no clothes for are somebody all the same: "the harbor master", "a dwarf foreman", "an old beggar woman"
TRADES = r"(?:potters?|[a-z]+mongers?|weavers?|tanners?|cobblers?|shoemakers?|coopers?|tinkers?|carpenters?|masons?|brewers?|glassblowers?|candlemakers?|beekeepers?|ferrym[ae]n|gravediggers?|locksmiths?|roofers?|ropemakers?|dyers?|scribes?)"
ALSO = rf"(?:{TRADES}|officers?|fishers?|overseers?|[\w-]*(?:(?<![\w-])|(?<!hu)(?<!ger)(?<!ro)(?<!snow)(?<!straw))(?:m[ae]n|master|masters|mistress|mistresses)|wom[ae]n|jugglers?|acrobats?|teenagers?|youths?|idiots?|simpletons?|husbands?|wi(?:fe|ves)|(?:grand|step|god)?(?:fathers?|mothers?|sons?|daughters?)|brothers?|sisters?|uncles?|aunts?|cousins?|nephews?|nieces?|(?<!is )(?<!are )(?<!was )(?:wounded|injured)(?!\s+(?!(?:who|lie|lies|sit|are|is|and|in|on|at)\b)[a-z])|cats?|pupils?|golems?|masseurs?|masseuses?|(?<!\bof )(?:{'|'.join(one.words for one in nearest.ANIMALS if not one.words.startswith('fish'))})(?!\s+(?:ponds?|coops?|lofts?|pens?|markets?|traps?|sheds?|yards?|soup|stew|pie|milk|cheese|dung|fights?|races?|races?|shows?|songs?)\b)|(?<=\ba )(?:bigger|larger|smaller|older|younger|stronger) one|another(?:\s+one)?(?=\s+[a-z]+s\b))"
VERBS = re.compile(r"(?:guards?|watch|cooks?|judges?|fools?|counts?|nurses?|suspects?|witness(?:es)?|tutors?)$", re.I)  # "a golem guards a door" is no guard, and "two clerks count money" no count
WHOM = re.compile(r"\s+(?:the|an?|him|her|them|it|his|their|money|coins?|gold|silver|stolen|nuggets|gems|jewels|sheep|cards|votes|sacks|barrels|meat|dinner|supper|soup|stew)\b", re.I)  # after a verb
AFTER = re.compile(r"\s+(?:tracks?|prints?|paws?|dens?|lairs?|hideouts?|camps?|outposts?|(?:guest\s+)?rooms?|quarters|towers?|barracks|posts?|pelts?|skins?|furs?|hides?(?!\s+(?:behind|under|in|from|there|and|near|on|at|by|among|amongst|between|beside|beneath|inside|next to|close to|around|with|when|while|alone|away|himself|herself|themselves)\b|\s*[.,;!?]|(?<=s)\s*$)|bones?|meat|eggs?|cage|kennel|carts?|wagons?|carriages?|webs?|nests?|costumes?|" + nearest.THEIRS + r"|family(?=[^.;!?\n]{0,60}:))\b"
                   r"|\s+(?:is\s+)?(?:(?:roasted|turning|turned|roasting|roasts?|turns?|sizzles?|cooks?)\s+)?(?:on|over)\s+(?:an?|the)\s+(?:roasting\s+)?(?:spit|skewer|grill)\b"  # "a big fire with a boar on a spit"
                   r"|(?:['’]s?)?\s+(?:heads?|antlers?|horns?|feathers?|skulls?|graves?|tombs?|coffins?|statues?|pelts?|skins?|coops?|pens?|folds?|paddocks?|hutch(?:es)?|cotes?|st(?:y|ies)|camps?(?=\s*:))\b", re.I)  # what is left of an animal is none, a horse cart is no horse, and who is in a "traveler's camp: .." stands behind it
# Who is only spoken of: "tells why people fall ill", "a letter to his wife". Meat is no animal: "roast boar", "three hunters roast a deer". And who "sleeps drunk" is no drunk besides
OF_WHOM = re.compile(rf"\b{LET_IN}\s+of\s+(?:each|every|all|any)\s+(?:[\w-]+\s+)?$", re.I)  # "wants to see the papers of every traveler"
ONLY_TOLD = re.compile(r"\bmourn(?:s|ing)?\s+(?:for\s+|over\s+)?(?:(?:the|an?)\s+(?:death|loss|passing|fate|fall)\s+of\s+)?(?:(?:the|his|her|their|an?)\s+)?(?:[\w-]+\s+)?$|\bgiv(?:es?|ing)\s+(?:[a-z]+\s+)?(?:advice|directions|counsel)\s+to\s+(?:[\w-]+\s+){0,2}$|\b(?:know|find(?:s|ing)? out|found out|learn|tell|ask|wonder|discover|remember|reveal|explain|understand)\w*(?:\s+(?:him|her|them|(?:the\s+)?players?))?\s+(?:why|who|whom|what|how|where|when|whether|if)\b[^,.;:!?\n]*$"
                       r"|\b(?:knows?|knew|suspects?|remembers?)\s+(?:the|his|her|their|an?)\s+(?:[\w-]+\s+)?$|\b(?:writes?|writing|reads?|reading|dictates?)\s+(?:an?|the|his|her|their|many|some)\s+(?:[\w-]+\s+)?(?:letters?|poems?|notes?|songs?)\s+(?:to|for)\s+(?:[\w'’-]+\s+){0,2}$", re.I)
AWAITED = re.compile(r"\b(?:wait(?:s|ing)?|long(?:s|ing)?|hop(?:es|ing)|watch(?:es|ing))\s+for\s+(?:(?:an?|the|his|her|their|some|more|new|late)\s+)*(?:(?!(?:and|with|at|in|on|by)\b)[a-z-]+\s+)?$", re.I)  # "a ferryman waits for travelers", "a mother waits for her son": they aren't here yet
FOR_DINNER = re.compile(r"\b(?:pluck|skin|roast|butcher|gut|fry|frie|carve|cook|bake|boil|eat|stew|slaughter)(?:s|es|ing)?\s+(?:(?:an?|the|his|her|their|two|three|some)\s+)?(?:(?!(?:and|for|with|at|in|on|by)\b)[a-z-]+\s+)?$", re.I)  # "a cook plucks a goose": nobody makes a goose for it
PICTURED = re.compile(r"\b(?:prices?|costs?|value|loss|deaths?|murders?|absence|portraits?|paintings?|pictures?|statues?|statuettes?|busts?|figurines?|tapestr(?:y|ies)|drawings?|mosaics?|carvings?|reliefs?|effig(?:y|ies)|masks?|songs?|tales?|legends?|stor(?:y|ies)|memor(?:y|ies))\s+of\s+(?:(?:an?|the|his|her|their|our|some|two|three|late|old|young|dead|former|great|first|last)\s+)*(?:[\w-]+\s+){0,2}?$", re.I)  # nobody stands there who hangs on the wall
TOLD_ABOUT = re.compile(r"\b(?:tell|talk|speak|sing|dream|whisper|gossip|complain|boast|worr|wonder|think)(?:s|ing|y|ies|ying)?\s+(?:[\w'’-]+\s+){0,3}?(?:about|of)\s+(?:(?:an?|the|his|her|their|our)\s+)?(?:[a-z-]+\s+){0,2}?$", re.I)  # nor whoever is only spoken of
# Nor who is only a part of what somebody went through: "because his wife left him", "who was betrayed by his brother", "who was once a thief"
WENT_THROUGH = re.compile(r"\bbecause\s+(?:his|her|their)\s+(?:[a-z-]+\s+)?$|(?:\b(?:was|were|been)|,)\s+(?:[a-z]+ly\s+)?[a-z]+(?:ed|en|wn|ught)\s+by\s+(?:his|her|their)\s+(?:[a-z-]+\s+)?$"
                          r"|\bwho\s+(?:was|were|had\s+been|used\s+to\s+be)\s+(?:(?:once|formerly|never|only|long ago)\s+)*(?:an?\s+)?(?:[a-z-]+\s+)?$", re.I)
MEAT = re.compile(r"(?<![\w-])(?:fried|grilled|smoked|salted|baked|boiled|stuffed|half-eaten|slaughtered|butchered|skinned|(?:eat|roast|grill|fry|fri|skin|butcher|carv|chew)(?:e?s|ed|e|ing)?(?:\s+on)?)\s+(?:(?:an?|the|some|two|three|whole|half|wild|young|fat|big)\s+)*$", re.I)
IS_SO = re.compile(r"\b(?:(?:sleep|lie|sit|stand|fall|look|seem|get|play)s?|is|are|was|were|very|half|dead)\s+$", re.I)
READS = re.compile(r"\b(?:letter|note|book|scroll|diary|sign|map|contract|ledger)s?\b[^.;!?\n]*\b(?:that|which|how|about|from|of)\b[^.;!?\n]*$", re.I)  # who is only written of
JOINT = re.compile(r"\s*(?:,\s*|\b)(?:(?:and|with|in|wearing|wears?|dressed in|clad in|holding|holds?|carrying|carr(?:y|ies)|armed with|has|have|who (?:wears?|has|have|holds?|carr(?:y|ies)))\b\s*)*", re.I)
STOP = re.compile(r"\s*[,.;:!?\n]|\s+(?:and|with|in|at|by|on|near|next|beside|behind|before|who|that|which|while|wearing|holding|carrying|armed|for|from|to|around|sits?|stands?|walks?|serves?|works?|tells?|sells?)\b", re.I)
ONE_OF_THEM = re.compile(rf"\b(?P<who>(?:one|{NUMBER.pattern})\s+of\s+(?:them|these|those))\s+(?P<what>(?:wears?|has|have|carr(?:ies|y)|holds?|(?:is|are)\s+(?:dressed|clad)\s+in)\s[^.;:!?\n]+)", re.I)
NONE = re.compile(r"\b(?:without|no(?!\s+(?:longer|more|less|other)\b)|remove|delete|get rid of|take away)\s+(?:any\s+|the\s+|all\s+)?", re.I)
WASHED = re.compile(r"\b(?:wash|rins|scrub|wring|dr(?:y|i)|hang|fold|iron|sew|mend|patch|sell|buy|carr(?:y|i)|bring|fetch|steal|sort|dye|make)(?:e?s|ing)?(?:\s+(?:up|out))?\s+(?:(?:the|their|his|her|some|old|dirty|wet|clean)\s+)*$", re.I)  # nobody wears these at the river
ALL_THEIRS = re.compile(r"\b(?:clothes|clothing|outfits?)\b", re.I)


# Nobody can list all trades. Somebody is also who is told to be a man or an elf ("Ignatia, a woman with red hair", "the warden, a tall woman"), and whoever is called after what they do: a bidder, an auctioneer, a novelist
BEING = r"(?:(?!(?:and|or|of|in|with)\b)[a-z-]+[ ]){0,3}(?:m[ae]n|wom[ae]n|boys?|girls?|el(?:f|ves)|dwar(?:f|ves)|gnomes?|halflings?|half-?[ ]?(?:orc|elf|orcs|elves)|orcs?|humans?|person|fellow|figure|creature)\b"
TOLD_LIST = re.compile(r"\b(?:tell|talk|speak|sing|dream|whisper|gossip|complain|boast)(?:s|ing|y|ies|ying)?\s+(?:[\w'’-]+\s+){0,3}?(?:about|of)\s+(?:(?:the|his|her|their|our)\s+(?:(?!(?:and|who|that)\b)[\w'’-]+\s+){0,2}?(?!and\b)[\w'’-]+(?:\s*,\s+(?:and\s+)?|\s+and\s+))+(?:the|his|her|their|our)\s+(?:[a-z-]+\s+){0,2}?$", re.I)
NOTHING_MORE = re.compile(r"\s*(?:$|[.;:!?\n,]|and\s+(?:the|his|her|their|our)\b)", re.I)  # "tells of the war, the dragon and the king": the king is told of, if nothing is said that he does here
TOLD = re.compile(rf"(?<![\w'’-])(?:(?P<name>[A-Z][a-zà-ÿ]{{2,}})|(?i:{FIRST}|the|its|his|her|their)\s+(?:(?!(?:of|and|in)\b)[a-z-]+\s+){{0,2}}?(?P<noun>[a-z-]{{3,}})(?:\s+of\s+(?:the|an?)\s+[\w-]+)?)(?=\s*,\s*(?:an?|the)\s+{BEING})")
PLACE_FIRST = re.compile(r"(?:^|[.;:!?\n]|,\s*and\b|\boutside\s*,|\binside\s*,)\s*(?:right\s+|far\s+|deep\s+)?(?:by|near|at|on|in|under|beside|behind|before|around|along|outside|inside|from|across|over|above|below|beneath|opposite|next to|close to|in front of|on top of|at the \w+ of|in the \w+ of)\s+$", re.I)  # "By the well, an old man sleeps": the well is no man
CALLED_SO = re.compile(r"(?<![\w'’-])(?:(?!reindeer|career)[a-z]{3,}(?:eer|maker|teller|bearer|keeper|hunter|catcher|charmer|trader|dancer|singer|drummer|piper|bidder|buyer|dealer|lender|digger|driver|rider|runner|robber|mourner|worshipper|torturer|tamer|trainer|swimmer|climber|bather|beggar"
                       r"|folk)|(?:fortune |story)?teller|bearer|keeper|hunter|catcher|charmer|trader|dancer|bidder|drummer|tamer|trainer|apprentice|pupil|student|scholar|assistant|helper|worker|doctor|physician|healer|conductor|crier|servant|slave|pilgrim|piper|buyer|dealer|digger|driver|rider|robber|surgeon|refugee|fugitive|patient|cultist|neighbou?r|novice|abbot|abbess|warden|butcher|barber|printer|clerk|miner|hag|crone|twin|orphan|florist|artist|pianist"
                       r"|organist|harpist|flutist|lutist|violinist|fiddler|seller|hawker|(?:flute|lute|harp|drum|fiddle|violin|horn|lyre|pipe|bagpipe|cello|organ|piano)[ -]player|apothecary|chemist|hermit|lookout|sentinel|nomad|exile|spectator|visitor|passenger|traveller|traveler|author|poet|painter|sculptor|actor|actress|singer|conjurer|contortionist|tightrope walker|fire eater|knife thrower"
                       r"|lizardfolk|kobold|gnoll|troll)(?:e?s)?(?![\w'’-])", re.I)


MORE_OF = re.compile(rf"(?<![\w'’-])(?:{NUMBER.pattern}|some|several|a few|many)\s+(?P<more>more|others)\s+(?:of (?:them|these|those)\s+)?(?=(?:who\s+)?(?:are\s+|{STANDS}\b|{ACTS}\b|(?:watch|talk|play|guard|wait|listen|cheer|clap|gather|come|look)\b))", re.I)  # "Ten more stand and sit at long tables": of those who were told before


HOME_OF = re.compile(r"\b(?:camp|village|town|city|house|school|guild|land|island|den|quarter)s?\s+of\s+(?:the\s+)?$", re.I)  # "a camp of refugees" is a place. Who lives there is told later


IS_ONE = re.compile(rf"^an?\s+(?:[\w-]+\s+){{0,5}}?{whoswho.BEING}$", re.I)  # "a one-eyed old man"


SO = "called|named"
ALONE = re.compile(rf"(?:^|(?<=[.!?;:,\n]\s)|(?<=[.!?][\"'”’]\s)|(?<=[.!?;:\n])|(?<=\band\s)|(?<=\bbut\s)|(?<=\bwhile\s)|(?<=\bwhere\s))(?P<like>(?:[Oo]ld|[Yy]oung|[Ll]ittle|[Bb]ig|[Bb]lind|[Ff]at|[Mm]ad|[Pp]oor)\s+)?(?!{cast.NO_NAME}\b|{FIRST}\b|(?:Time|Music|Smoke|Fire|Snow|Rain|Wind|Water|Moss|Ivy|Light|Fog|Everything|Nothing|Something|Everyone|Anybody|Anyone|Someone|Whoever|Many|Some|All|Both|Most|Several|Few)\b)(?P<name>[A-ZÀ-Þ][a-zà-ÿ]{{2,}})(?=\s+(?:tells|hammers|forges|carries|stirs\b|peels|weaves|sews|digs|chops|counts|paints|polishes|sharpens|tends|feeds|snores|shouts|pumps|begs|asks|gives|sells|wants|weeps|laughs|sits|reads|drinks|sleeps|sweeps|knows|teaches|cooks|loves|prays|kneels|dances|sings|works|wears|offers|pays|needs|smiles|waits|plays|(?:guards|watches)\s+(?:the|an?|his|her|their)|juggles|stirs|mends|bakes|patrols|paces|leans|rests|hums|whistles|smokes|writes|talks|stands\s+(?:at|behind|by|beside|before|near|next\s+to)\s+(?:the|an?)\s+(?:bar|counter|table|door|gate|window|stove|fire|fireplace|altar|throne|well|anvil|desk|stage|stairs)|(?:is|was)\s+(?:worried|afraid|angry|sad|happy|sick|ill|old|young|tired|looking)|has\s+(?:lost|been|no|never|a\s+(?:secret|beard)))\b)")  # "Lene begs the player ..": nobody said who she is


def doers(text, found, things=()):
    """[(start, end)] of those whom nobody listed. found: who is known already, things: where a thing is called so"""
    out, hits = [], []
    for hit in TOLD.finditer(text):
        if hit["noun"] and hit["noun"].endswith("s") and not hit["noun"].endswith("ss") and re.match(r"(?:an?|one)\s", hit[0], re.I):
            continue  # "a fire burns, an old man .."
        if hit["noun"] and PLACE_FIRST.search(text[:hit.start()]):
            continue
        clause = max((stop.end() for stop in re.finditer(r"[,.;:!?\n]|\band\b", text[:hit.start("noun")])), default=0) if hit["noun"] else 0
        if hit["noun"] and any(clause <= start and end < hit.start("noun") for start, end in found):
            continue  # "two thugs play cards, a boy sleeps", "a woman hangs lanterns over her door, an old man ..": what somebody does something with is nobody
        hits.append(hit.span("name" if hit["name"] else "noun"))
    for hit in ALONE.finditer(text):
        if hit["name"] not in re.findall(r"[\w'’-]+", text[:hit.start()]) and not (rest := text[hit.end():]) == "" and not re.search(rf"\b(?:{SO})\s+{re.escape(hit['name'])}\b", rest):
            hits.append((hit.start("like") if hit["like"] else hit.start("name"), hit.end("name")))  # "Old Borin"
    for start, end in [*hits, *(hit.span() for hit in CALLED_SO.finditer(text))]:
        near = [*found, *things, *out]
        if any(a < end and start < b or b <= start and re.fullmatch(r"\s+(?:[A-Z][\w'’-]*\s+)*", text[b:start]) and ((a, b) not in things or (start, end) in hits) for a, b in near) or OWN.fullmatch(text[start:end]) or HOME_OF.search(text[:start]):
            continue
        out.append((start, end))
    return out


@functools.cache
def called_somebody():
    return re.compile(rf"(?:\w+[ -])?(?:{wanted.trades()}|{ALSO}|{BEING}|{CALLED_SO.pattern})", re.I)


def somebody(noun):
    """Whether this word is one for a trade or for a kind of people"""
    return bool(called_somebody().fullmatch(noun))


def rows():
    """The creatures of the palette, so that crows are somebody, too: those of the game, and of the module if one is open"""
    now = hasattr(bench, "open_now") and bench.open_now()
    return palette.rows("creature", bench.own_files() if now else {}, tuple(bench.module_haks()) if now else ())


def with_ours(wish, creatures):
    """These, and the animals that the game has none of and that are made as soon as somebody names them: "six sheep" are somebody as six deer are"""
    ours = [name for bring in nearest.BRINGS for _, name in bring(wish, {row["path"][-1] for row in creatures})] if creatures else []
    return [*creatures, *({**creatures[0], "path": [*creatures[0]["path"][:-1], name]} for name in ours)]


PREY = re.compile(rf"(?<!\ba )(?<!\bthe )(?<!\ban )(?<!\bhis )(?<!\bher )(?<!\btheir )\b(?:takes?|took|taken|steals?|stole|stolen|stealing|kills?|killed|killing|eats|ate|eaten|devours?|devoured|slaughters?|slaughtered|snatch(?:es|ed)?|carr(?:ies|ied) off|lost|loses?)\s+"
                  rf"(?:(?!(?:with|and|to|from|in|at|on|by|near|beside)\b)[\w-]+\s+){{0,4}}$", re.I)


SHADE, IN_THE = re.compile(r"\bshadows?$", re.I), re.compile(r"\b(?:in|into|from|out of|through|behind|among|within|between)\s+(?:the\s+|an?\s+|its\s+|his\s+|her\s+|their\s+)?(?:[a-z]+\s+)?shadows?$", re.I)


def is_gone(wish, start, what):
    """Whether an animal is what somebody took, ate or lost: "the wolf that takes a lamb every night" has a wolf in it. "A lost lamb" is there, and waits to be found"""
    if SHADE.search(what):
        return bool(IN_THE.search(wish[max(0, start - 40):start + len(what)]))  # "three bandits lurk in the shadows" put two monsters called Shadow beside them
    return bool(BEAST.search(what) and PREY.search(wish[max(0, start - 60):start]))


COUNTS = re.compile(r"counts?\s+(?:(?:the|his|her|their|its|some|all)\s+)*(?:stolen\s+|gold\s+|silver\s+)?(?:money|coins?|gold|silver|days|sheep|loot|treasures?|bodies|prisoners|stock|sacks|barrels|crates|stars|steps)\b", re.I)  # no nobleman: "they drink and count money"


# "A choir", "a patrol of six", "a family of four": make_person knows who they are, and nobody is named
ON_ITS_WAY = rf"(?:\s+(?:(?:is|has)\s+)?(?:resting|camped|stopped|halted|rests|camps|halts|stops))?{sites.LANDS}"  # "a caravan rests in the desert" is a place, see sites.MADE_THERE
TOGETHER = re.compile(rf"(?<![\w'’-])(?:an?|the|his|her|their|another|one|two|three)\s+(?:(?:small|little|large|big|huge|whole|noisy|loud|silent|armed|night|royal|old|young|poor|hungry|cheering|angry|drunken|noble|rich|merchant|peasant|refugee|goblin|orc|dwarven|elven)\s+)*"
                      rf"(?P<what>(?:choir|(?:adventuring\s+party|circus\s+troupe|(?:trade\s+|merchant\s+|camel\s+)?caravan)(?!\s+(?:of|stops?|wagons?|guards?|masters?|leaders?|camps?|sites?|routes?|rest)\b|{ON_ITS_WAY})|audience|crew|council|congregation|patrol|garrison|orchestra|couple|family|gang|procession|mob|throng|horde)(?:\s+of\s+(?:{NUMBER.pattern})(?=\s*(?:$|[,.;:!?\n]|\b(?:in|on|at|by|near|who|that|with|and|sings?|stands?|sits?|waits?|prays?|walks?|guards?)\b)))?)"
                      r"(?![\w'’-])(?!\s*:|\s+(?:of\s+[a-z]|stalls?|rooms?|halls?|chambers?|quarters|lofts?|benches|members?|cabins?|mess|crypts?|tombs?|graves?|houses?|homes?|heirlooms?|portraits?|trees?|crests?|boats?|ships?|routes?|books?|robes?))", re.I)


def somebodies(wish, creatures):
    """[(where, the words for a kind of somebody)] in their order"""
    trade = lambda what: re.sub(rf"^(?:{FIRST}\s+)+", "", what, flags=re.I)  # a trade may take the word before it along: "six guests" as well as "wedding guests"
    found = [(start + len(what) - len(trade(what)), start + len(what)) for start, what, kind, *_ in wanted.spots(wish, creatures) if kind == "somebody" and what not in naming.MORE]  # and somebody in the palette may be called Six
    text = wanted.NAMED.sub(wanted.blank, wanted.NOT.sub(wanted.blank, wish))
    for hit in re.finditer(rf"(?<![\w'’-])(?:(?:{people.HERDED}|horses?|dogs?|hounds?|beasts?|bears?|lions?|tigers?|falcons?|snakes?|serpents?|cobras?|spiders?|monsters?)\s+(?:{people.HANDLES})|{ALSO})(?![\w'’-])", text, re.I):  # "a camel driver" is no camel
        before = next((one for one in found if re.fullmatch(r"\s+", text[one[1]:hit.start()] or "-") or one[0] <= hit.start() < one[1]), None)
        if before and before[1] < hit.end():  # "a dwarf foreman" is one
            found = [(before[0], hit.end()) if one == before else one for one in found if one == before or not before[0] <= one[0] < hit.end()]  # and a goat herder is no herder besides
        elif not before:
            of = re.search(rf"(?<![\w'’-])(?!{FIRST}\s)[\w-]+\s+$", text[:hit.start()], re.I) if re.search("master|mistress", hit[0], re.I) else None  # a harbor master is no other one
            found = [*(one for one in found if not hit.start() <= one[0] < hit.end()), (of.start() if of else hit.start(), hit.end())]  # nor is a horse thief a thief besides
    found = [*found, *(hit.span("what") for hit in TOGETHER.finditer(text) if not any(a < hit.end() and hit.start("what") < b for a, b in found))]
    found += doers(text, found, [(start, start + len(what)) for start, what, kind, *_ in wanted.spots(wish, creatures) if kind != "somebody"])
    out = []
    alone = lambda start, end: re.search(rf"(?:^|\s)(?:(?!one\b){NUMBER.pattern}|who|that|to|\w+[^s\W]s|people|men|women|children|folk)\s+$", wish[:start], re.I) and furniture.one_of(wish[start:end].lower()) == wish[start:end].lower()  # "four guard the door"
    verb = lambda start, end: VERBS.search(wish[start:end]) and WHOM.match(wish[end:]) and (alone(start, end) or re.search(r"[\w'’-]+\s+$", wish[:start]) and not re.search(rf"(?:^|[.,;:]|\b(?:{FIRST}|and|with|of|old|young))\s+$", re.sub(r"\bone\s+$", "x ", wish[:start]), re.I))
    said = lambda start, end: furniture.one_of(wish[start:end].lower())
    listens = whereto.those_who_get(wish)
    known = lambda start, end: any(a <= start and end <= b and re.match(r"(?:the|his|her|their)\b", wish[a:b], re.I) for a, b in listens) and any(other[0] != start and said(*other) == said(start, end) for other in found)  # "tells the children a story. Three children sit there"
    found = [(start, end) for start, end in found if not verb(start, end) and not known(start, end) and not COUNTS.match(wish, start) and not AFTER.match(wish, end) and not READS.search(wish[:start])
             and not OF_WHOM.search(wish[:start]) and not OF_WHOM.search(wish[:end - len(wish[start:end].split()[-1])]) and not ONLY_TOLD.search(wish[:start]) and not PICTURED.search(wish[:start]) and not TOLD_ABOUT.search(wish[:start]) and not FOR_DINNER.search(wish[:start]) and not AWAITED.search(wish[:start]) and not (TOLD_LIST.search(wish[:start]) and NOTHING_MORE.match(wish, end)) and not WENT_THROUGH.search(wish[:start]) and not MEAT.search(wish[:start]) and not (re.fullmatch("(?:drunk|wounded|injured|sick)", wish[start:end], re.I) and IS_SO.search(wish[:start]))
             and not (re.match("['’]", wish[end:]) and any(other[0] != start and said(*other) == said(start, end) for other in found))]
    found += [hit.span("more") for hit in MORE_OF.finditer(wish) if not any(a < hit.end() and hit.start() < b for a, b in found)]
    for start, end in sorted(found):
        if out and wish[out[-1][1]:start].isspace() and wish[out[-1][1]:start].count("\n") == 0:  # "human priests" are a race and a trade of the same ones
            out[-1] = (out[-1][0], end)
        else:
            out.append((start, end))
    return [(start, wish[start:end]) for start, end in out]


def looks(wish, start, end, about):
    """What follows somebody and is worn, held or grown: "in red robes, with a white beard" are two"""
    out, at = [], start
    if skipped := FROM.match(wish, at, end):
        at = skipped.end()
    given = re.search(r"\b(?:give|hand)s?(?:\s+[\w'’-]+){1,5}$", wish[:start], re.I)  # "give the king a red cloak"
    while at < end and ((joint := JOINT.match(wish, at, end))[0].strip() or given and not out):
        piece = joint.end()
        stop = STOP.search(wish, piece, end)
        own = [*OWN.finditer(wish, piece, stop.start() if stop else end)]
        if own and re.search(r"\b(?:gives?|free|when|if)\b|^(?:hidden|lost|stolen|found|buried|broken|sold|taken|[a-z]+ed)\s+(?:the|an?|his|her|their)\b", wish[piece:own[-1].start()], re.I):  # nobody wears what they have hidden  # "gives the boy free when one brings her the staff"
            break
        shade = COLORS.match(wish, piece, end) if re.search(r"\b(?:in|wear\w*)\s*$", joint[0], re.I) else None
        if not own and not shade or re.match(r"(?:do|make|give|put|choose|add)\b", wish[piece:], re.I):  # "a cook, and do their clothes"
            break
        at = own[-1].end() if own else shade.end()
        at = of.end() if own and (of := OF_WHAT.match(wish, at, end)) else at  # what stands behind it is what they do: "in a red cloak talks to"
        out.append(Demand(wish[piece:at], "looks", about=about, start=piece, how=f'make_person(area="AREA", name="the name of {about} who is there", who="with {wish[piece:at]}")'))
    return out


THERE_THEN = re.compile(rf"(?:(?:{groups.AT})\s+)?(?:the|an?|his|her)\s+(?:[\w'’-]+\s+)??[\w'’-]+(?=\s*(?:$|[,.;:!?\n]|\b(?:and|while|in|with|of)\b))", re.I)


@functools.lru_cache(16)
def retold(wish):
    beasts = functools.cache(lambda: {naming.singular(row["path"][-1].lower().split()[-1]) for row in with_ours(wish, rows()) if row["path"][-1].split()})
    return whoswho.told(wish, somebody, lambda noun: naming.singular(noun.lower()) in beasts())


VERB_BEFORE = re.compile(r"(?:(?<![\w'’-])(?!(?:them|these|those)\b)(?:[A-ZÀ-Þ][\w'’-]+|he|she|they)\s+|\band\s+)(?:wears?|ha(?:s|ve)|carr(?:ies|y)|holds?|(?:is|are)\s+(?:wearing|carrying|holding|dressed\s+in|clad\s+in))\s+$", re.I)


def put_back(wish, so_far):
    """A wish with the words of each thing that somebody guards: demands.apart took "a pearl on a pedestal" out of it, and of "a temple with a pearl on a pedestal, guarded by two lizardmen" the temple was left to be guarded"""
    for by in whereto.DONE_BY.finditer(wish):
        till = by.start("all")
        for one in sorted((one for one in so_far if one.kind == "thing" and one.start >= 0), key=lambda one: -one.start):  # "a pearl", "on" and "a pedestal" may be three
            end = one.start + len(one.words)
            if end <= till and wish[one.start:end].isspace() and re.fullmatch(r"[\s,]*(?:(?:on|in|under|behind|beside|before|near|that|which|is|are|stands?|lies?)\s+)*", wish[end:till]):
                wish, till = wish[:one.start] + one.words + wish[end:], one.start
    return wish


def hears(wish, so_far=()):
    """[Demand] about people, in the user's own words: whoswho.py brings what they said into one form, and here it goes back into theirs"""
    wish = put_back(wish, so_far)
    plain, titled = retold(wish)
    before, words, out = [], {}, []
    for one in so_far:
        if one.start >= 0 and (there := plain.here(one.start, one.start + len(one.words))):
            now = plain.text[slice(*there)]
            before.append(one._replace(start=there[0], words=now if now.strip() else one.words[:len(now)].ljust(len(now))))  # what demands.apart took out of the wish is known by its own words
    for one in heard(plain.text, before):
        if not (said := plain.said(one.start, one.start + len(one.words))):
            continue
        start, end = said
        if re.search(r"[.!?\n]\s", wish[start:end]) and not re.search(r"[.!?\n]\s", one.words):  # "the smith works. The smith, Borin, is a stout man": his name stands in a later sentence
            (start, end), *more = plain.runs(one.start, one.start + len(one.words))
            if more and one.kind == "person":
                begins = max(stop.end() for stop in re.finditer(r"[.!?\n]\s+", wish[:more[-1][0]]))
                out.append(Demand(wish[begins:more[-1][1]], "looks", about=wish[start:end], start=begins))
        if one.kind == "looks" and (hit := VERB_BEFORE.search(wish[:start])) and plain.text != wish:  # "Olda wears a blue coat" stands in a sentence of its own
            start = hit.start()
        if one.kind == "looks" and (hit := whoswho.WHERE.match(wish, end)):
            end = hit.end()
        words.setdefault(one.words, wish[start:end])
        about = words.get(one.about, one.about)
        how = re.sub(r"  +", " ", one.how).replace(f"the name of {one.about} who is there", f"the name of {about} who is there")
        for name, full in titled.items():
            how = re.sub(rf"(?<!{re.escape(full.split()[0])} )(?<![\w'’-]){re.escape(name)}(?![\w'’-])", full, how)
        out.append(one._replace(words=wish[start:end], start=start, about=about, how=how))
    for end, begins, does in groups.each_placed(wish, somebody):  # "Mira sits at the bar, Jorin at the table": he sits, too, and nobody asked where
        one = next((one for one in out if one.kind == "person" and one.end == end), None)
        if one and (place := THERE_THEN.match(wish, begins)):
            who = re.sub(r"^(?:an?|his|her)\s", "the ", one.words)
            out.append(Demand(place[0], "doing", about=one.words, start=begins, how=f'make_person(area="AREA", who="{who} {does[0].strip()} {place[0]}")'))
    told = [(one.start, one.start + len(one.words)) for one in out if one.kind == "looks" and one.about]
    return [one for one in out if one.kind != "looks" or one.about or not any(a <= one.start and one.start + len(one.words) <= b for a, b in told)]  # "He is called Borin" says it, and "called Borin" not once more


def heard(wish, so_far=()):
    """[Demand] about people, in a wish as whoswho.py writes it"""
    creatures, out, known = with_ours(wish, rows()), [], set()
    sounds = [(one.start, one.end) for one in so_far if one.kind == "mood" and one.how.startswith("make_sound(")]  # "crows, an owl and a bell that tolls" are only heard
    those, folk = [(start, what) for start, what in somebodies(wish, creatures) if not any(a <= start < b for a, b in sounds) and not is_gone(wish, start, what)], []
    for start, what in those:
        begins = whole(wish, start)  # "A priest tells why the king ..": no words of somebody before them
        folk.append((begins if not folk or begins >= folk[-1][1] else start, start + len(what), what))
    folk = cast.introduced(wish, folk)
    sites = [(one.start, one.end, one.words) for one in so_far if one.kind == "room"]
    those = {one.start: one for one in cast.on_their_side(wish, cast.figures(wish, folk, [(one.start, one.end) for one in so_far if one.kind in ("talk", "quest")], [one.words for one in so_far if one.kind == "thing" and not one.about], [(one.start, one.words) for one in so_far if one.kind == "thing"], [one.words for one in so_far if one.kind in ("room", "area")]), sites)}
    for n, (start, end, what) in enumerate(folk):
        crowd = [old for old in out if old.kind == "person" and old.many > 1]
        same = max(crowd, key=lambda old: old.many).words.split()[-1] if what.lower() in ("more", "others") and crowd else ""  # the most of those before: ten more villagers, and no third fiddler
        one = furniture.one_of(what.lower())
        again = one in known and start not in those and re.match(r"(?:the|his|her|their)\s", wish[start:end], re.I)  # who was spoken of already is nobody new
        if not again and (figure := those.get(start)) and figure.place == cast.NOWHERE:
            continue  # "her daughter is lost" asks for a talk of her, and for nobody who stands beside her
        if not again and (figure := those.get(start)):
            line = figure.line.replace('"', "'").replace("\n", "\\n")  # all that is said of them, whole, see cast.py
            line = wish[start:end] if re.fullmatch(rf"one|{NUMBER.pattern}", line.strip(), re.I) else line  # "Between two guards sits a girl": of the two nothing else is said
            line = re.sub(r"\b(?:more|others)\b", same, line, count=1, flags=re.I) if same else line
            if figure.title and (hit := cast.before_them(wish, start, end)) and hit["name"] == figure.title:  # "Marta, a stout innkeeper": what she does later is told of Marta
                start = wish.rindex(hit["name"], 0, start)
            elif n + 1 < len(folk) and folk[n + 1][0] not in those and wish[end:folk[n + 1][0]].strip() == "," and WHO_IS.match(wish[start:folk[n + 1][1]]):  # "Marta, a stout woman": both are words for her
                end = folk[n + 1][1]
            elif n + 1 < len(folk) and folk[n + 1][0] not in those and re.fullmatch(r"\s*,\s+", wish[end:folk[n + 1][0]]) and re.match(r"an?\s", wish[folk[n + 1][0]:]):  # "the keeper Osgar, a one-eyed man": of these words nobody makes one more
                out.append(Demand(wish[slice(*folk[n + 1][:2])], "looks", about=wish[start:end], start=folk[n + 1][0], how=f'make_person(area="AREA", who="{line}")' if line else ""))
            out.append(Demand(wish[start:end], "person", max(1, figure.many), start=start, place=str(figure.place) if figure.place >= 0 else "", how=f'make_person(area="AREA", who="{line}")' if line else ""))
        known.add(one)
        people_there = [old.words for old in out if old.kind == "person"]
        last = next((words for words in people_there if re.search(rf"\b{re.escape(one)}\b", furniture.one_of(words.lower()))), people_there[-1] if people_there and not again and start not in those else wish[start:end])  # "the keeper Osgar, a one-eyed man with a beard": it is his
        out += looks(wish, end, folk[n + 1][0] if n + 1 < len(folk) else len(wish), last)
    for hit in ONE_OF_THEM.finditer(wish):  # "Three guards stand at the gate. One of them wears a red cloak"
        those = [one for one in out if one.kind == "person" and one.many > 1 and one.start < hit.start()]
        if those and all(one.start + len(one.words) <= hit.start("what") or one.start >= hit.end() for one in out):
            if its := looks(wish, hit.end("who"), hit.end(), those[-1].words):
                out.append(its[-1]._replace(words=wish[hit.start():its[-1].end], start=hit.start()))  # with "one of them", so that nobody looks for three red cloaks
    for hit in NONE.finditer(wish):
        after = re.split(r"[,.;:!?\n]", wish[hit.end():])[0]
        out += [Demand(wish[hit.start():hit.end() + begins + len(what)], "person", 0, start=hit.start()) for begins, what in somebodies(after, creatures)[:1]]
    if folk:  # "do their clothes": of everybody
        out += [Demand(hit[0], "looks", about="everybody", start=hit.start()) for hit in ALL_THEIRS.finditer(wish) if not WASHED.search(wish[:hit.start()]) and not any(one.start <= hit.start() < one.end for one in out)]
    return out
