"""Who is asked for in a wish, for demands.HEARS: each somebody with their number, what is said of their looks, clothes and weapons, and who shall not be there. What they do and say is not
heard here: it stays open until a library knows it"""
import re

import cast, furniture, naming, palette, people, wanted
from demands import ACTS, FIRST, LET_IN, NUMBER, SHADES, STANDS, WHO_IS, Demand, number, whole
from shelf import bench

BODY = r"(?:beards?|mou?staches?|hair(?:ed)?|braids?|eyes?|skin|scars?|scarred|tattoos?|wings?|tails?|horns?|bald)"
WORN = (r"(?:armou?r|chain ?mail|plate(?: mail)?|leathers?|clothe?s|clothing|outfits?|rags|dress(?:es)?|gowns?|robes?|uniforms?|tunics?|tabards?|coats?|aprons?|helmets?|helms?|hats?|hoods?|caps?|masks?|crowns?|circlets?"
        r"|cloaks?|capes?|boots|shoes|gloves|gauntlets|bracers|belts?|rings?|amulets?|necklaces?|jewel(?:le)?ry|furs?|silks?)")
HELD = (r"(?:weapons?|(?:long|short|great|bastard |two-handed )?swords?|(?:battle|great|hand)?axes?|(?:long|short|cross)?bows?|(?:quarter)?sta(?:ff|ffs|ves)|(?:war)?hammers?|spears?|halberds?|maces?|daggers?|kni(?:fe|ves)"
        r"|scythes?|sickles?|clubs?|flails?|morningstars?|rapiers?|scimitars?|katanas?|slings?|whips?|tridents?|pikes?|lances?|shields?|torch(?:es)?|lanterns?|wands?)")
OWN = re.compile(rf"\b(?:{BODY}|{WORN}|{HELD})\b", re.I)
COLORS = re.compile(rf"{SHADES}(?:\s+and\s+{SHADES})?\b", re.I)  # "two guards in blue and gold"
FROM = re.compile(r"\s+(?:from|of)\s+(?:(?:the|an?)\s+)?[\w'’-]+(?=\s+(?:in|with|wearing|dressed|clad|holding|carrying|armed)\b)", re.I)  # "an ambassador from the desert in white"
# Trades that people.py has no clothes for are somebody all the same: "the harbor master", "a dwarf foreman", "an old beggar woman"
TRADES = r"(?:potters?|[a-z]+mongers?|weavers?|tanners?|cobblers?|shoemakers?|coopers?|tinkers?|carpenters?|masons?|brewers?|glassblowers?|candlemakers?|beekeepers?|ferrym[ae]n|gravediggers?|locksmiths?|roofers?|ropemakers?|dyers?|scribes?)"
ALSO = rf"(?:{TRADES}|officers?|overseers?|[\w-]*(?:(?<![\w-])|(?<!hu)(?<!ger)(?<!ro))(?:m[ae]n|master|masters|mistress|mistresses)|wom[ae]n|jugglers?|acrobats?|husbands?|wi(?:fe|ves)|(?:grand)?(?:fathers?|mothers?|sons?|daughters?)|brothers?|sisters?|uncles?|aunts?|cousins?|nephews?|nieces?|(?<!is )(?<!are )(?<!was )(?:wounded|injured)(?!\s+(?!(?:who|lie|lies|sit|are|is|and|in|on|at)\b)[a-z])|cats?|pupils?|golems?|(?<=\ba )(?:bigger|larger|smaller|older|younger|stronger) one|another(?=\s+[a-z]+s\b))"
VERBS = re.compile(r"(?:guards?|watch|cooks?|judges?|fools?|counts?|nurses?)$", re.I)  # "a golem guards a door" is no guard, and "two clerks count money" no count
WHOM = re.compile(r"\s+(?:the|an?|him|her|them|it|his|their|money|coins?|gold|silver|sheep|cards|votes|sacks|barrels|meat|dinner|supper|soup|stew)\b", re.I)  # after a verb
AFTER = re.compile(r"\s+(?:tracks?|prints?|paws?|dens?|lairs?|hideouts?|camps?|outposts?|(?:guest\s+)?rooms?|quarters|towers?|barracks|posts?|pelts?|skins?|furs?|hides?(?!\s+(?:behind|under|in|from|there|and)\b|\s*[.,;!?])|bones?|meat|eggs?|cage|kennel|carts?|wagons?|carriages?|webs?|nests?|costumes?|family(?=[^.;!?\n]{0,60}:))\b"
                   r"|(?:['’]s?)?\s+(?:heads?|antlers?|horns?|feathers?|skulls?|graves?|tombs?|coffins?|statues?|pelts?|skins?|camps?(?=\s*:))\b", re.I)  # what is left of an animal is none, a horse cart is no horse, and who is in a "traveler's camp: .." stands behind it
# Who is only spoken of: "tells why people fall ill", "a letter to his wife". Meat is no animal: "roast boar", "three hunters roast a deer". And who "sleeps drunk" is no drunk besides
OF_WHOM = re.compile(rf"\b{LET_IN}\s+of\s+(?:each|every|all|any)\s+(?:[\w-]+\s+)?$", re.I)  # "wants to see the papers of every traveler"
ONLY_TOLD = re.compile(r"\b(?:know|find(?:s|ing)? out|found out|learn|tell|ask|wonder|discover|remember|reveal|explain|understand)\w*(?:\s+(?:him|her|them|(?:the\s+)?players?))?\s+(?:why|who|whom|what|how|where|when|whether|if)\b[^,.;:!?\n]*$"
                       r"|\b(?:knows?|knew|suspects?|remembers?)\s+(?:the|his|her|their|an?)\s+(?:[\w-]+\s+)?$|\b(?:writes?|writing|reads?|reading|dictates?)\s+(?:an?|the|his|her|their|many|some)\s+(?:[\w-]+\s+)?(?:letters?|poems?|notes?|songs?)\s+(?:to|for)\s+(?:[\w'’-]+\s+){0,2}$", re.I)
MEAT = re.compile(r"(?<![\w-])(?:fried|grilled|smoked|salted|baked|boiled|stuffed|half-eaten|slaughtered|butchered|skinned|(?:eat|roast|grill|fry|fri|skin|butcher|carv|chew)(?:e?s|ed|e|ing)?(?:\s+on)?)\s+(?:(?:an?|the|some|two|three|whole|half|wild|young|fat|big)\s+)*$", re.I)
IS_SO = re.compile(r"\b(?:(?:sleep|lie|sit|stand|fall|look|seem|get|play)s?|is|are|was|were|very|half|dead)\s+$", re.I)
READS = re.compile(r"\b(?:letter|note|book|scroll|diary|sign|map|contract|ledger)s?\b[^.;!?\n]*\b(?:that|which|how|about|from|of)\b[^.;!?\n]*$", re.I)  # who is only written of
JOINT = re.compile(r"\s*(?:,\s*|\b)(?:(?:and|with|in|wearing|wears?|dressed in|clad in|holding|holds?|carrying|carr(?:y|ies)|armed with|has|have|who (?:wears?|has|have|holds?|carr(?:y|ies)))\b\s*)*", re.I)
STOP = re.compile(r"\s*[,.;:!?\n]|\s+(?:and|with|in|at|by|on|near|next|beside|behind|before|who|that|which|while|wearing|holding|carrying|armed|for|from|to|around|sits?|stands?|walks?|serves?|works?|tells?|sells?)\b", re.I)
NONE = re.compile(r"\b(?:without|no|remove|delete|get rid of|take away)\s+(?:any\s+|the\s+|all\s+)?", re.I)
ALL_THEIRS = re.compile(r"\b(?:clothes|clothing|outfits?)\b", re.I)


# Nobody can list all trades. Somebody is also who is told to be a man or an elf ("Ignatia, a woman with red hair", "the warden, a tall woman"), and whoever is called after what they do: a bidder, an auctioneer, a novelist
BEING = r"(?:(?!(?:and|or|of|in|with)\b)[a-z-]+[ ]){0,3}(?:m[ae]n|wom[ae]n|boys?|girls?|el(?:f|ves)|dwar(?:f|ves)|gnomes?|halflings?|half-?[ ]?(?:orc|elf|orcs|elves)|orcs?|humans?|person|fellow|figure|creature)\b"
TOLD = re.compile(rf"(?<![\w'’-])(?:(?P<name>[A-Z][a-zà-ÿ]{{2,}})|(?i:{FIRST}|the|its|his|her|their)\s+(?:(?!(?:of|and|in)\b)[a-z-]+\s+){{0,2}}?(?P<noun>[a-z-]{{3,}})(?:\s+of\s+(?:the|an?)\s+[\w-]+)?)(?=\s*,\s*(?:an?|the)\s+{BEING})")
CALLED_SO = re.compile(r"(?<![\w'’-])(?:(?!reindeer|career)[a-z]{3,}(?:eer|maker|teller|bearer|keeper|hunter|catcher|trader|dancer|singer|drummer|piper|bidder|buyer|dealer|lender|digger|driver|rider|runner|robber|mourner|worshipper|torturer|tamer|trainer|swimmer|climber|bather|beggar"
                       r"|folk)|(?:fortune |story)?teller|bearer|keeper|hunter|catcher|trader|dancer|bidder|drummer|tamer|trainer|apprentice|pupil|student|scholar|assistant|helper|worker|doctor|physician|healer|conductor|crier|servant|slave|pilgrim|piper|buyer|dealer|digger|driver|rider|robber|surgeon|refugee|fugitive|patient|cultist|neighbou?r|novice|abbot|abbess|warden|butcher|barber|printer|clerk|miner|hag|crone|twin|orphan|florist|artist|pianist"
                       r"|organist|harpist|flutist|lutist|violinist|fiddler|seller|hawker|(?:flute|lute|harp|drum|fiddle|violin|horn|lyre|pipe|bagpipe|cello|organ|piano)[ -]player|apothecary|chemist|hermit|lookout|sentinel|nomad|exile|spectator|visitor|passenger|traveller|traveler|author|poet|painter|sculptor|actor|actress|singer|conjurer|contortionist|tightrope walker|fire eater|knife thrower"
                       r"|lizardfolk|kobold|gnoll|troll)(?:e?s)?(?![\w'’-])", re.I)


MORE_OF = re.compile(rf"(?<![\w'’-])(?:{NUMBER.pattern}|some|several|a few|many)\s+(?P<more>more|others)\s+(?:of (?:them|these|those)\s+)?(?=(?:who\s+)?(?:are\s+|{STANDS}\b|{ACTS}\b|(?:watch|talk|play|guard|wait|listen|cheer|clap|gather|come|look)\b))", re.I)  # "Ten more stand and sit at long tables": of those who were told before


HOME_OF = re.compile(r"\b(?:camp|village|town|city|house|school|guild|land|island|den|quarter)s?\s+of\s+(?:the\s+)?$", re.I)  # "a camp of refugees" is a place. Who lives there is told later


def doers(text, found, things=()):
    """[(start, end)] of those whom nobody listed. found: who is known already, things: where a thing is called so"""
    out, hits = [], []
    for hit in TOLD.finditer(text):
        if hit["noun"] and hit["noun"].endswith("s") and not hit["noun"].endswith("ss") and re.match(r"(?:an?|one)\s", hit[0], re.I):
            continue  # "a fire burns, an old man .."
        hits.append(hit.span("name" if hit["name"] else "noun"))
    for start, end in [*hits, *(hit.span() for hit in CALLED_SO.finditer(text))]:
        near = [*found, *things, *out]
        if any(a < end and start < b or b <= start and re.fullmatch(r"\s+(?:[A-Z][\w'’-]*\s+)*", text[b:start]) and ((a, b) not in things or (start, end) in hits) for a, b in near) or OWN.fullmatch(text[start:end]) or HOME_OF.search(text[:start]):
            continue
        out.append((start, end))
    return out


def rows():
    """The creatures of the palette, so that crows are somebody, too: those of the game, and of the module if one is open"""
    now = hasattr(bench, "open_now") and bench.open_now()
    return palette.rows("creature", bench.own_files() if now else {}, tuple(bench.module_haks()) if now else ())


COUNTS = re.compile(r"counts?\s+(?:(?:the|his|her|their|its|some|all)\s+)*(?:stolen\s+|gold\s+|silver\s+)?(?:money|coins?|gold|silver|days|sheep|loot|treasures?|bodies|prisoners|stock|sacks|barrels|crates|stars|steps)\b", re.I)  # no nobleman: "they drink and count money"


def somebodies(wish, creatures):
    """[(where, the words for a kind of somebody)] in their order"""
    trade = lambda what: re.sub(rf"^(?:{FIRST}\s+)+", "", what, flags=re.I)  # a trade may take the word before it along: "six guests" as well as "wedding guests"
    found = [(start + len(what) - len(trade(what)), start + len(what)) for start, what, kind, *_ in wanted.spots(wish, creatures) if kind == "somebody" and what not in naming.MORE]  # and somebody in the palette may be called Six
    text = wanted.NAMED.sub(wanted.blank, wanted.NOT.sub(wanted.blank, wish))
    for hit in re.finditer(rf"(?<![\w'’-]){ALSO}(?![\w'’-])", text, re.I):
        before = next((one for one in found if re.fullmatch(r"\s+", text[one[1]:hit.start()] or "-") or one[0] <= hit.start() < one[1]), None)
        if before and before[1] < hit.end():  # "a dwarf foreman" is one
            found[found.index(before)] = (before[0], hit.end())
        elif not before:
            of = re.search(rf"(?<![\w'’-])(?!{FIRST}\s)[\w-]+\s+$", text[:hit.start()], re.I) if re.search("master|mistress", hit[0], re.I) else None  # a harbor master is no other one
            found.append((of.start() if of else hit.start(), hit.end()))
    found += doers(text, found, [(start, start + len(what)) for start, what, kind, *_ in wanted.spots(wish, creatures) if kind != "somebody"])
    out = []
    alone = lambda start, end: re.search(rf"(?:^|\s)(?:(?!one\b){NUMBER.pattern}|who|that|to|\w+[^s\W]s|people|men|women|children|folk)\s+$", wish[:start], re.I) and furniture.one_of(wish[start:end].lower()) == wish[start:end].lower()  # "four guard the door"
    verb = lambda start, end: VERBS.search(wish[start:end]) and WHOM.match(wish[end:]) and (alone(start, end) or re.search(r"[\w'’-]+\s+$", wish[:start]) and not re.search(rf"(?:^|[.,;:]|\b(?:{FIRST}|and|with|of|old|young))\s+$", re.sub(r"\bone\s+$", "x ", wish[:start]), re.I))
    said = lambda start, end: furniture.one_of(wish[start:end].lower())
    found = [(start, end) for start, end in found if not verb(start, end) and not COUNTS.match(wish, start) and not AFTER.match(wish, end) and not READS.search(wish[:start])
             and not OF_WHOM.search(wish[:start]) and not OF_WHOM.search(wish[:end - len(wish[start:end].split()[-1])]) and not ONLY_TOLD.search(wish[:start]) and not MEAT.search(wish[:start]) and not (re.fullmatch("(?:drunk|wounded|injured|sick)", wish[start:end], re.I) and IS_SO.search(wish[:start]))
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
        at = own[-1].end() if own else shade.end()  # what stands behind it is what they do: "in a red cloak talks to"
        out.append(Demand(wish[piece:at], "looks", about=about, start=piece, how=f'make_person(area="AREA", name="the name of {about} who is there", who="with {wish[piece:at]}")'))
    return out


def hears(wish, so_far=()):
    """[Demand] about people"""
    creatures, out, known = rows(), [], set()
    sounds = [(one.start, one.end) for one in so_far if one.kind == "mood" and one.how.startswith("make_sound(")]  # "crows, an owl and a bell that tolls" are only heard
    those, folk = [(start, what) for start, what in somebodies(wish, creatures) if not any(a <= start < b for a, b in sounds)], []
    for start, what in those:
        begins = whole(wish, start)  # "A priest tells why the king ..": no words of somebody before them
        folk.append((begins if not folk or begins >= folk[-1][1] else start, start + len(what), what))
    folk = cast.introduced(wish, folk)
    sites = [(one.start, one.end, one.words) for one in so_far if one.kind == "room"]
    those = {one.start: one for one in cast.on_their_side(wish, cast.figures(wish, folk, [(one.start, one.end) for one in so_far if one.kind in ("talk", "quest")], [one.words for one in so_far if one.kind == "thing"]), sites)}
    for n, (start, end, what) in enumerate(folk):
        crowd = [old for old in out if old.kind == "person" and old.many > 1]
        same = max(crowd, key=lambda old: old.many).words.split()[-1] if what.lower() in ("more", "others") and crowd else ""  # the most of those before: ten more villagers, and no third fiddler
        one = furniture.one_of(what.lower())
        again = one in known and start not in those and re.match(r"(?:the|his|her|their)\s", wish[start:end], re.I)  # who was spoken of already is nobody new
        if not again and (figure := those.get(start)) and figure.place == cast.NOWHERE:
            continue  # "her daughter is lost" asks for a talk of her, and for nobody who stands beside her
        if not again and (figure := those.get(start)):
            line = figure.line.replace('"', "'").replace("\n", "\\n")  # all that is said of them, whole, see cast.py
            line = re.sub(r"\b(?:more|others)\b", same, line, count=1, flags=re.I) if same else line
            if figure.title and (hit := cast.before_them(wish, start, end)) and hit["name"] == figure.title:  # "Marta, a stout innkeeper": what she does later is told of Marta
                start = wish.rindex(hit["name"], 0, start)
            elif n + 1 < len(folk) and folk[n + 1][0] not in those and wish[end:folk[n + 1][0]].strip() == "," and WHO_IS.match(wish[start:folk[n + 1][1]]):  # "Marta, a stout woman": both are words for her
                end = folk[n + 1][1]
            out.append(Demand(wish[start:end], "person", max(1, figure.many), start=start, place=str(figure.place) if figure.place >= 0 else "", how=f'make_person(area="AREA", who="{line}")' if line else ""))
        known.add(one)
        people_there = [old.words for old in out if old.kind == "person"]
        last = next((words for words in people_there if re.search(rf"\b{re.escape(one)}\b", furniture.one_of(words.lower()))), people_there[-1] if people_there and not again and start not in those else wish[start:end])  # "the keeper Osgar, a one-eyed man with a beard": it is his
        out += looks(wish, end, folk[n + 1][0] if n + 1 < len(folk) else len(wish), last)
    for hit in NONE.finditer(wish):
        after = re.split(r"[,.;:!?\n]", wish[hit.end():])[0]
        out += [Demand(wish[hit.start():hit.end() + begins + len(what)], "person", 0, start=hit.start()) for begins, what in somebodies(after, creatures)[:1]]
    if folk:  # "do their clothes": of everybody
        out += [Demand(hit[0], "looks", about="everybody", start=hit.start()) for hit in ALL_THEIRS.finditer(wish) if not any(one.start <= hit.start() < one.end for one in out)]
    return out
