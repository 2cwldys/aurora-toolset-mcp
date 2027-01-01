"""Tools and pieces of nature in a wish that no furniture word and no palette knows, such as picks, shovels and ore, and things that glow: for demands.HEARS and demands.CHECKS. The shapes of recipes.py
are the words. Furniture and all that the palette has, the library rooms hears"""
import contextlib
import math
import re

import creatures
import demands
import enclosing
import filled
import footprint
import furniture
import madeof
import maker
import naming
import onground
import plans
import recipes
import roomsense
import statues
import walk
import whereto
from demands import MISSING, THERE, WRONG, Demand
from shelf import bench

KNOWN = {name: shape for name, shape in recipes.SHAPES.items() if shape.group in ("tools", "nature") and shape.build.__module__ not in ("handy", "grown", "stately", "statues", "tales", "drowned", "homestead") or name in ("hammock", "painted scenery", "snowman")}  # words such as "ring", "market" or "steps" mean too much else, and so do those of handy.py: "she saw a boat". A list of things names them, see listed
SAID = re.compile("|".join(shape.words.pattern for shape in KNOWN.values()), re.I)
GLOWING = re.compile(r"\b(?:glowing|luminous|shining|gleaming|phosphorescent)\b", re.I)
LIST = re.compile(r"(?::|\bwith|\blit by)\s+(?P<list>[^.:;!?\n]+)", re.I)
AT_REST = r"(?:stands?|lies?|lay|hangs?|leans?|floats?|rests?)"
THERE_ARE = re.compile(rf"(?:^|(?<=[.;!?\n]))\s*(?:(?:on|in|along|behind|at|around|under|inside|between|before|beside|near|next to|above|over|all around|everywhere)\b[^.,:;!?\n]*?\s+(?:{AT_REST}|(?:is|are)(?!\s+[a-z]+ed\b))|there\s+(?:is|are))\s+(?P<list>[^.:;!?\n]+)", re.I)  # "Along the walls lean oars and a mast"
SUBJECT = re.compile(rf"(?:^|(?<=[.;,!?\n])|\band\b)\s*(?P<list>(?:{demands.FIRST})\s[^.,:;!?\n]+?)(?=\s+{AT_REST}\b)", re.I)  # "Two oars and a mast lie there"
UPON = re.compile(rf"(?:^|(?<=[.;!?\n]))\s*(?:on|in|behind|around|between)\s+(?P<list>(?!one\b){demands.NUMBER.pattern}\s[^.,:;!?\n]+?)(?=\s+{AT_REST}\b)", re.I)  # "On two trestles lies a boat": they are there, too
PIECE = re.compile(rf"\s*(?:and\s+)?(?P<what>(?:{demands.FIRST}\s+)?(?:(?!(?:and|or|of|with|in|on|at|by|for|from|to|who|that|which|is|are|the|his|her|their|its)\b)[a-z][\w'’-]*\s+){{0,2}}(?!(?:and|or)\b)[a-z][\w'’-]*)(?=\s*$|\s+(?:of|with|in|on|at|by|for|from|beside|near|around|under|and)\b)", re.I)
ON = re.compile(r"\b(?:tables?|desks?|altars?|shel(?:f|ves)|counters?|bars?)$", re.I)
DOES = re.compile(r"\s(?:walks?|sleeps?|sings?|dances?|paces|kneels?|sits?|shouts?|tastes?|runs?|talks?)\b", re.I)  # "a man walks to and fro" is somebody whom others hear
NO_THING = re.compile(r"(?:[aeiouy][a-z-]*ing|ness|ly|ed|\b(?:more|others|(?<=^a )green|(?<=^the )green|chambers?|rooms?|halls?|caves?|levels?|floors?|doors?|ways?(?: (?:out|in|up|down))?|exits?|entrances?|traps?|rewards?|quests?|journals?|entry|entries|part(?:y|ies)|groups?|nights?|days?|hours?|years?|lines?|stor(?:y|ies)|secrets?|surprises?|myster(?:y|ies)|dangers?|ends?|names?|colors?|meters?|steps|feet|miles?|apart|sounds?|songs?|rows?|sides?|lots|plenty|kinds?|pieces|packs?|pairs?|walks|tastes|shouts|looks|talks|asks|tells|gives|takes|makes|goes|comes|runs|sits|stands|lies|sleeps|waits|works|plays|drinks|eats|sings|dances|prays|laughs|weeps|smells|smokes|snores|whispers|wanders|watches|reads|writes|sells|serves|guards|leads|keeps|holds|wears|shovels(?= \w)|lookouts?|sentr(?:y|ies)|sentinels?)|light|music|wind|rain|snow|ice|fog|mist|smoke|darkness|air|sky|people|gold|water|arm(?:y|ies)|crowds?|bands?|answers|speech(?:es)?|contests?|competitions?|tournaments?|festivals?|feasts?|fairs?|toasts?|jokes?|prayers?|dances|m[ae]n|wom[ae]n|boys?|girls?|child|children|el(?:f|ves)|dwar(?:f|ves)|gnomes?|orcs?)$", re.I)
WORN = re.compile(r"\b(?:robes?|cloaks?|coats?|capes?|dress(?:es)?|gowns?|tunics?|vests?|shirts?|trousers|aprons?|togas?|clothes|rags|uniforms?|armou?r|hoods?|hats?|caps?|helmets?|crowns?|masks?|glasses|spectacles|belts?|boots|gloves|jewelry|hair|beards?|scars?|eyes)$", re.I)
REFERS = re.compile(r"\b(?:before|behind|beside|near|next to|by|at|on|under|over|above|around|to|through|from)\s+(?:(?:the|an?|his|her|its|their|each|every)\s+)?(?:[\w-]+\s+)?$", re.I)


GROWN = re.compile(r"(?<!shoe )(?<!coat )(?:trees?|bush(?:es)?)$", re.I)  # the game has some, and they are looked for first
GAMES_OWN = re.compile(rf"(?:{demands.FIRST}\s+)?(?:wooden\s+|old\s+|plain\s+)*(?:stocks|gallows|wheelbarrows?|rafts?|hitching posts?|sundials?|looms?)$", re.I)  # so are these, which need no hak then. With a look or a load they are ours
IN_A_VASE = re.compile(r"\b(?:vases?|(?:flower ?)?pots?|jars?|bowls?|baskets?|urns?|planters?|tubs?)\s+(?:(?:full|filled)\s+)?(?:with|of)\s+(?:[\w-]+\s+){0,2}$", re.I)  # what grows there stands on no ground of its own
BLOOMS = re.compile(r"(?:flowers?|roses|daisies|poppies|violets|lilacs|blossoms|ferns?|reeds?|rushes|wheat|grass)$", re.I)


TICKS = re.compile(rf"(?<![\w'’-])(?P<what>(?:{demands.FIRST}\s+)?(?:(?!(?:and|or|of|with|in|on|at|by|for|to|the|an?)\b)[a-z][\w'’-]*\s+){{0,2}}clocks?)\s+(?:(?:is|are)\s+)?(?:\w+ly\s+)?(?:tick(?:s|ing)?|chim(?:es?|ing))\b(?:\s+(?:\w+ly|away))?"
                   r"(?:\s+(?P<at>(?:on|at|against|near)\s+(?:the|an?)\s+wall)\b)?", re.I)
CLOCK = re.compile(r"\bclocks?\b", re.I)


TRIMMED = re.compile(rf"\s+(?P<with>with\s+(?:(?:{demands.SHADES})(?:\s*,\s*|\s+and\s+)){{0,3}}(?:(?!(?:and|or|the|his|her)\b)[\w-]+\s+){{0,2}}(?:ribbons?|bands?|straps?|hinges?|fittings?|carvings?|runes?|stripes?|spikes?|studs?|handles?|wheels?))\b", re.I)  # what belongs to it


SET_ON = re.compile(rf"\s+(?:{AT_REST}\s+|(?:is|are)\s+)?(?P<at>(?:on|upon|on top of)\s+(?:the|an?|his|her|their)\s+{whereto.TOPS})\b", re.I)


SET_FIRST = re.compile(rf"(?:^|[.;,:!?\n]|\b(?:and|while|but)\b)\s*(?P<at>(?:on|upon|on top of)\s+(?:the|an?|his|her|their)\s+{whereto.TOPS})\s*,?\s+(?:there\s+)?{furniture.AT_REST}\s+{furniture.LISTED}", re.I)  # "On the shelf stands an owl"


def on_top(wish, start, end):
    """The match for what something stands on whose name is there in the wish, or None"""
    return SET_ON.match(wish, end) or SET_FIRST.search(wish[:start])


def laid_at(wish, start, end):
    """furniture.laid, and a road first: "in the middle of the street" is one place, and no middle of a room"""
    return (road["at"], road.start("at")) if (road := ON_ROAD.match(wish, end)) else furniture.laid(wish, start, end)


def set_on(words, wish, start):
    """"On the shelf" as a wish of its own, for what stands there: [Demand]. start: where these words begin in the wish"""
    end = start + len(words)
    at = on_top(wish, start, end)
    laid = None if at else laid_at(wish, start, end)
    return [Demand(at["at"], "thing", about=words, start=at.start("at"), how=made(words, wish, end))] if at else [Demand(laid[0], "thing", about=words, start=laid[1])] if laid else []


def trimmings(words, wish, end):
    """"With red and white ribbons" in one piece, for whoever looks at it: the call has these words, and no file tells their colors"""
    return [Demand(hit["with"], "thing", about=words, start=hit.start("with"))] if (hit := TRIMMED.match(wish, end)) else []


def held_by(words):
    """The word that is counted: of "sacks of grain" the sacks"""
    return re.split(rf"\s+{FULL_OF}\s", words, flags=re.I)[0].split()[-1]


def made(words, wish, end):
    """The call that makes what these words name, with their number and with its trimmings, which stand behind them. end: where the words end in the wish"""
    trimmed, noun, said = TRIMMED.match(wish, end), held_by(words), words
    if on := re.search(ON_A_SPIT, words, re.I):  # so that who sits "around the spit" finds it, and it is no Boar Roasts on a Spit Over the Fire
        return f'make_thing(what="{words}", name="{naming.singular(on[0].split()[0]).capitalize()} on a Spit", area="AREA")'
    if not re.match(rf"{demands.FIRST}\s", words, re.I) and furniture.one_of(noun.lower()) != noun.lower():
        words = f"{demands.number(words, noun.lower())} {words}"  # "scarecrows" are two at least
    at = on_top(wish, end - len(said), end)
    laid = None if at else laid_at(wish, end - len(said), end)
    words = re.sub(r"\b(clocks?)$", r"mantel \1", words, flags=re.I) if at else words  # the other one is as tall as a man
    where = f' {at["at"][0].lower()}{at["at"][1:]}' if at else f" {laid[0][0].lower()}{laid[0][1:]}" if laid else ""
    how = f'make_thing(what="{words}{" " + trimmed["with"] if trimmed else ""}{where}", area="AREA")'
    theirs = GROWN.search(words) and kind_of_tree(words) in ("", "tree", "bare tree", "bush") or GAMES_OWN.match(words) and not trimmed  # an apple tree is none of the game's own
    return f'furnish(area="AREA", what="{words}{where}")\n{how}' if theirs else how


def hears(wish, so_far=()):
    full = [hit.span() for hit in re.finditer(LADEN, wish, re.I)]  # "flour sacks" are more than sacks
    so_far = [one for one in so_far if one.kind != "thing" or not any(a <= one.start and one.end <= b and one.end - one.start < b - a for a, b in full)]
    out = played(wish, so_far)
    taken = [(one.start, one.end) for one in so_far if one.kind and not (one.kind == "thing" and not one.about and (one.how.startswith("make_thing(") or GROWN.search(one.words) or GAMES_OWN.match(one.words)) or one.kind == "thing" and SAID.fullmatch(one.words.split()[-1]) or one.kind == "looks" and GLOWING.fullmatch(one.words))]
    for hit in SAID.finditer(wish):
        if re.search(r"\b(?:one|he|she|it|who|that|and)\s+$", wish[:hit.start()], re.I) and hit[0].lower().endswith("s") and re.match(r"\s+(?:the|an?|his|her|their|some|coal|earth|sand|snow|dirt|dung|wood|grain|wheat|ore|gravel)\b", wish[hit.end():], re.I):
            continue  # "one shovels coal" has a shovel in no other way than in their hands
        if BLOOMS.search(hit[0]) and IN_A_VASE.search(wish[:hit.start()]):
            continue
        start, end = demands.whole(wish, hit.start()), naming.made_of_it(wish, *hit.span()) or hit.end()  # "a stone quern" is no stone, "a hay cart" no hay
        if end > hit.end() and is_built(wish[start:end]):  # whoever builds "a stone hut" hears it
            continue
        if all(end <= a or start >= b for a, b in taken) and not REFERS.search(wish[:hit.start()]):
            words = wish[start:end]
            noun = words.split()[-1].lower() if end > hit.end() else hit[0].lower()
            taken.append((start, end))
            if not any(one.start == start and one.kind == "thing" and one.words == words for one in so_far if "furnish" in one.how):  # that one was heard by somebody who can furnish with it
                out.append(Demand(words, "thing", 1 if noun in ("ore", "firewood", "lumber") else demands.number(words, noun), start=start, how=made(words, wish, end)))
                out += [*set_on(words, wish, start), *trimmings(words, wish, end)]
    for hit in TICKS.finditer(wish):  # "A clock ticks on the wall": it is there. No clock of ours hangs, so it stands at the wall. If another sentence tells where it stands, that one counts
        if all(hit.end("what") <= a or hit.start("what") >= b for a, b in taken) and not CLOCK.search(wish[:hit.start("what")] + wish[hit.end("what"):]):
            taken.append(hit.span("what"))
            words = hit["what"]
            out.append(Demand(words, "thing", demands.number(words, words.split()[-1].lower()), start=hit.start("what"), how=f'make_thing(what="{words}{" at the wall" if hit["at"] else ""}", area="AREA")'))
            if hit["at"]:
                out.append(Demand(hit["at"], "thing", about=words, start=hit.start("at")))
    for one in so_far:
        if one.kind == "thing" and not one.about and one.many and one.start not in {other.start for other in out}:
            out += trimmings(one.words, wish, one.end)  # of what others heard
    if so_far:  # in the second round all other libraries have said what they know
        out += listed(wish, [*taken, *((one.start, one.end) for one in out)], so_far)
    for hit in GLOWING.finditer(wish):
        if one := next((one for one in (*so_far, *out) if one.kind == "thing" and one.many and not one.about and hit.start() < one.end and re.fullmatch(r"[\s\w-]*", wish[hit.end():max(hit.end(), one.start)]) and one.start - hit.end() < 12), None):
            out.append(Demand(hit[0], "looks", about=one.words, start=hit.start(), how=f'make_thing(what="glowing {re.sub(rf"^{demands.FIRST} ", "", one.words, flags=re.I)}", area="AREA")'))
    return out


WORKS_IT = re.compile(r"\b(?:cutters?|masons?|carvers?|breakers?|sellers?|dealers?|traders?|merchants?|gatherers?|burners?|carriers?|collectors?)$", re.I)


def is_built(words):
    """Whether these words name a building, a piece of land or somebody with a trade, and nothing that is made: "a stone tower", "a rock garden", "a stone cutter" """
    with contextlib.suppress(ImportError):  # that library may not hang on the shelf
        import homes
        if homes.HOUSES.search(words) or homes.OTHERS.search(words) and not has_shape(words):
            return True
    return bool(WORKS_IT.search(words)) or no_thing(words, worn=False)


def no_thing(words, worn=True):
    """Whether somebody with a trade is meant, or a place: a trader in a list is made by others, or somebody else is called so"""
    if re.fullmatch(SIZES, words, re.I):
        return True  # "a hall 40 m long and 20 m wide" names two sizes and no second thing
    with contextlib.suppress(ImportError):  # that library may not hang on the shelf
        import people
        if any(re.search(rf"\b(?:{job[0]})$", words, re.I) for job in people.JOBS):
            return True
    with contextlib.suppress(ImportError):
        import sites
        if sites.NOUN.search(words):  # nor is a brewery a thing
            return True
    return worn and bool(WORN.search(words))  # and a vest is worn. A crown that lies on a table isn't


def listed(wish, taken, so_far):
    """What a list of things names and nobody knows: "ten beds, hammocks and a cannon" -> hammocks and a cannon. Somebody makes it, for it was asked for"""
    out, taken = [], [*taken, *(trimmed.span() for one in so_far if one.kind == "thing" and (trimmed := TRIMMED.match(wish, one.end)))]  # "a maypole with red and white ribbons" is one thing
    for some in (*LIST.finditer(wish), *THERE_ARE.finditer(wish), *SUBJECT.finditer(wish), *UPON.finditer(wish)):
        plain = some.re is LIST
        if plain and some[0][0] != ":" and any(one.kind and one.end <= some.start() and not wish[one.end:some.start()].strip() and not (one.kind in ("area", "room") or ON.search(one.words)) for one in so_far):
            continue  # "a man with a scar" is no list of things, and what a chest is filled with lies in it
        if some[0][0] == ":" and any(one.kind == "person" and one.many > 1 and one.end <= some.start() and not re.search(r"[.;!?\n:]", wish[one.end:some.start()]) for one in so_far):
            continue  # "ten monks live there: three write, two brew beer"
        before = max((one for one in so_far if one.kind and one.end <= some.start()), key=lambda one: one.end, default=None)
        laid_out = before is not None and before.kind in ("area", "room") and not wish[before.end:some.start()].strip()  # "a treasury with a golden mask": no room wears one
        at = some.start("list")
        for part in re.split(r"(,|\band\b|(?<=hall) with\b|(?<=room) with\b|(?<=yard) with\b|(?<=house) with\b|(?<=field) with\b|(?<=garden) with\b|(?<=square) with\b|(?<=cellar) with\b)", some["list"]):  # "a hall with a stage"
            start, at = at, at + len(part)
            if not (hit := PIECE.match(part)):
                continue
            words, a = hit["what"], start + hit.start("what")
            if BLOOMS.search(words) and IN_A_VASE.search(wish[:a]):
                continue
            many = re.match(rf"{demands.FIRST}\s", words, re.I)
            if (many or re.search(r"[^s]s$", words)) and len(words.split()) > bool(many) and not NO_THING.search(words) and not DOES.search(words) and not no_thing(words, plain and not (laid_out and has_shape(words))) and not re.match(r"(?:the|his|her|their|its|my|our|both|another|one)\b", words, re.I) and all(a + len(words) <= x or a >= y for x, y in taken):
                taken = [*taken, (a, a + len(words))]
                out.append(Demand(words, "thing", demands.number(words, words.split()[-1].lower()), start=a, how=made(words, wish, a + len(words))))
                out += [*set_on(words, wish, a), *trimmings(words, wish, a + len(words))]
    return out


TREES = re.compile("|".join([*(shape.words.pattern for name, shape in recipes.SHAPES.items() if shape.build.__module__ in ("grown", "greens") and "tree" in name), r"\b(?:berry|rose|thorn|holly|lilac|raspberry|blackberry|blueberry) ?bush(?:es)?\b"]), re.I)
A_FEW = rf"(?!the\b)(?:an?|one|another|some|several|a (?:few|couple of|pair of)|{demands.NUMBER.pattern})"
STANDS_THERE = re.compile(r"(?:^|[.,;:!?\n]|\b(?:and|with|has|have|is|are|stands?|grows?|rises?|(?<=[a-z] )between))\s*$", re.I)  # not "plants a tree", "under a tree" or "a carving of a tree"
WOOD = 12  # more of them are one, for villages, too (homes.FEW_TREES)


def grows(wish, so_far=()):
    """demands.WHOLE: trees that stand there. "There are three trees" was a wood, and "an apple tree" an apple. "The trees", "among the trees" and "many trees" stay the wood, which villages hears"""
    out = []
    for hit in TREES.finditer(wish):
        start = demands.whole(wish, hit.start())
        words = wish[start:hit.end()]
        many = demands.number(words, words.split()[-1].lower())
        its = next((one for one in reversed(so_far) if one.kind and one.end <= start), None)
        if not re.match(rf"{A_FEW}\s", words, re.I) or many > WOOD or not STANDS_THERE.search(wish[:start]) or its and its.kind in ("thing", "person") and re.fullmatch(r"\s+with\s+", wish[its.end:start], re.I):
            continue  # "a banner with three trees" has them on it
        out += [Demand(words, "thing", many, start=start, how=made(words, wish, hit.end())), *set_on(words, wish, start)]
    return out


ANYWHERE = ("grand piano", "piano", "organ", "market cross", "palisade", "gallows", "pillory", "dovecote", "chicken coop", "pen", "pigsty", "outhouse", "covered wagon", "wheelbarrow", "raft", "hitching post", "clothesline", "sundial", "loom",
            "spinning wheel", "butter churn", "stuffed crocodile", "suit of armor")  # words that mean nothing else, so they are heard outside of a list, too
ON_POSTS = r"\s+(?:on|with|between)\s+(?:[\w'’-]+\s+){0,2}(?:posts|poles)\b"
A_SHADE = rf"\b(?:(?:palm(?:[- ](?:roofed|leaf|thatched))?|thatched|straw|reed)\s+)?(?:sun ?(?:shades?|sails?)|awnings?|(?<=roofed\s)shades?|(?<=thatched\s)shades?|shades?(?={ON_POSTS}))\b(?:{ON_POSTS})?"  # no "canopy": that one is of leaves or of stars
FULL_OF = r"(?:(?:half\s+)?(?:full|filled|loaded|laden|heaped|piled(?:\s+high)?)\s+)?(?:of|with)"
ON_A_SPIT = r"\b(?:boars?|pigs?|hogs?|piglets?|lambs?|sheep|ox(?:en)?|deer|goats?|chickens?|meat)(?:\s+(?:(?:is\s+|are\s+)?(?:roasting|turning)|roasts?|turns?|sizzles?|cooks?))?\s+on\s+(?:an?|the)\s+(?:roasting\s+)?spit(?:\s+(?:over|above)\s+(?:an?|the)\s+(?:[a-z]+\s+)?(?:camp\s?)?fire)?\b"
LADEN = (rf"\b(?:carts?|wagons?|wheelbarrows?)\s+{FULL_OF}\s+(?:fresh\s+|dry\s+|yellow\s+)?(?:hay|straw)\b|\b(?:barrels?|casks?|kegs?)\s+{FULL_OF}\s+(?:(?!(?:the|an?|his|her|their)\b)[\w-]+\s+)?(?:beer|ale|wine|mead|cider|rum|brandy|water|oil|apples|fish|herrings?|salt|tar|gunpowder)\b"
         rf"|\b(?:sacks?|crates?)\s+{FULL_OF}\s+(?:(?!(?:the|an?|his|her|their)\b)[\w-]+\s+)?(?:grain|flour|corn|wheat|potatoes|onions|apples|fish|coal|salt|sugar|spices|vegetables|bottles)\b"
         rf"|{ON_A_SPIT}"
         r"|\b(?:rose|flower|floral|wedding|ivy|vine|blossom)\s(?:arch(?:es)?|arbou?rs?|bowers?)\b|\barch(?:es)?\s+(?:of|with|covered in|full of)\s+(?:\w+\s+)?(?:roses|flowers|vines|ivy|blossoms|leaves)\b"
         rf"|{maker.ITS_GOODS.pattern}")  # "a cart with hay" was a cart and a heap of hay, and of "a barrel of beer" the beer was left over
NAMED = re.compile("|".join((LADEN, *(recipes.SHAPES[name].words.pattern for name in ANYWHERE), A_SHADE)), re.I)  # the load first, or "a wheelbarrow with hay" ends before it
BEHIND_IT = re.compile(rf"\s+(?:(?:that|which)\s+)?(?:(?:{AT_REST}|is|are)\s+)?(?P<at>(?:(?:{furniture.NEXT_TO}|beside|next to|close to|by|near|behind|before|in front of|at)\s+(?:the|an?)\s+(?:[\w-]+\s+){{0,2}}?[\w-]+|in\s+(?:the|an?)\s+(?:[\w-]+\s+)?(?:corner|middle|cent(?:er|re))))(?=\s*(?:$|[.,;:!?\n]|(?:and|while|but)\b))", re.I)
IS_THERE = re.compile(r"(?:^|[.,;:!?\n]|\b(?:and|with|has|have|there (?:is|are|stands?)|stands?|(?<=[a-z] )between|a?round (?:it|the [\w'’-]+) (?:runs|goes)))\s*$", re.I)  # not "the heart is an organ" or "he builds an organ"
AT_IT = re.compile(r"\b(?:play(?:s|ing)?(?: on)?|(?:sit(?:s|ting)?|waits?|stands?|sings?|practices?) (?:at|by|beside|near|behind)|leans? (?:on|against|over)|in the shade of|under|beneath|below)\s+$", re.I)  # "a bard plays the piano": then one has to be there


IN_ITS_ROOM = re.compile(rf"\s+(?:{AT_REST}\s+)?(?P<at>in\s+the\s+(?:[a-z]+\s+)?(?:rooms?|\w*(?:hall|room)|chapel|temple|church|library|kitchen|cellar|parlou?r|salon|study|attic|nave))(?![\w'’-])", re.I)


def stands(wish, so_far=()):
    """demands.WHOLE: an organ, a piano, a market cross, a palisade or an awning that stands there. Only a list of things knew them, "a market cross" was a market, and "A palisade." an area by that name"""
    out, rings = [], closes(wish, so_far)
    for hit in NAMED.finditer(wish):
        start = demands.whole(wish, hit.start())
        if two := re.search(r"\b(?:an?|the|some|two|three|four)\s+(?:[a-z]+\s+){1,2}and\s+(?:[a-z]+\s+){1,2}(?:striped?|checkered|checked)\s+$", wish[:hit.start()], re.I):
            start = two.start()  # "a red and white striped awning" ended at its "and"
        words = wish[start:hit.end()]
        if any(ring.start <= start < ring.end for ring in rings) or re.search(r"[^\W\d]*[^\Ws]s\s+$", wish[start:hit.start()]):  # "a merchant sells barrels of beer"
            continue
        if "armo" in words.lower() and somebody_has(wish[:start]):  # "a knight with a suit of black armor" has it on
            continue
        first = re.match(r"the\s", words, re.I) and not re.search(r"\w", re.split(r"[.!?\n]", wish[:start])[-1]) and not NAMED.search(wish[:start])  # "The market cross stands in the middle"
        if (re.match(rf"{A_FEW}\s", words, re.I) or first or re.match(r"(?:sacks|bags|barrels|casks|kegs|crates|carts|wagons)\s|(?:laundry|washing)\b", words, re.I) or maker.ITS_GOODS.match(words)) and IS_THERE.search(wish[:start]):
            how, at = made(words, wish, hit.end()), ON_ROAD.match(wish, hit.end()) or BEHIND_IT.match(wish, hit.end())
            how = how.replace(f'{words}"', f'{words} {at["at"]}"') if at else how
            if (does := None if at else KEEPS.match(wish, hit.end())) and does["its"] and not re.search(r"\b(?:watch|look|gaze|tower)", does["does"], re.I):  # "a suit of armor guards the door"
                how = how.replace(f'{words}"', f'{words}, before {does["its"]}"')
            if not at and (room := IN_ITS_ROOM.match(wish, hit.end())):  # "a ghost plays the organ in the ballroom" had it in some other room
                how = re.sub(r'(make_thing\(what="[^"]*)"', rf'\1 {room["at"]}"', how, count=1)
            out += [Demand(words, "thing", demands.number(bare := re.sub(rf"{ON_POSTS}$", "", words, flags=re.I), held_by(bare).lower()), start=start, how=how), *([Demand(at["at"], "thing", about=words, start=at.start("at"), how=how)] if at else set_on(words, wish, start))]
            if does:  # "two suits of armor guard it"
                out.append(Demand(does["does"], "thing", about=words, start=does.start("does"), how=how))
            if ring := re.match(r"\s+(?P<at>(?:all\s+)?a?round\s+(?:it|(?:the|an?)\s+[\w'’-]+))\b", wish[hit.end():], re.I):  # of a whole village: no call goes around that, and one piece is no ring
                out.append(Demand(ring["at"], "thing", about=words, start=hit.end() + ring.start("at")))
    return out


SIZE = re.sub(r"\?P<\w+>", "?:", maker.AS_LONG)
SIZES = rf"{SIZE}(?:(?:\s*,)?\s+(?:and\s+)?{SIZE})*"  # "20 m long and 3 m high"
SIZED = re.compile(rf"(?<![\w'’-])(?P<what>{A_FEW}\s+(?:(?P<first>{SIZE})\s+)?(?:(?!(?:and|or|of|with|in|on|at|by|for|that|which|is|are)\b)[\w'’-]+\s+){{0,3}}?[\w'’-]+(?:\s+of\s+(?:an?\s+|the\s+)?(?:(?!(?:and|or|with|in|on|at|by|that|which|is|are)\b)[\w'’-]+\s+){{0,2}}?[\w'’-]+)?)"
                   rf"(?(first)|,?\s+(?:(?:that|which)\s+is\s+|(?:is|are|stands?)\s+)?(?:(?:about|almost|nearly|over|at least)\s+)?(?P<size>{SIZES}))(?![\w'’-])", re.I)
SAID_FIRST = re.compile(rf"(?:^|[.;!?\n]\s*)(?P<at>(?:by|at|under|beside|near|behind|before|next\s+to|in\s+front\s+of)\s+(?:the|an?)\s+[\w'’-]+)\s+(?:{AT_REST})\s+$", re.I)
BESIDE_IT = re.compile(rf"\s+(?:(?:that|which)\s+)?(?:{AT_REST}\s+)?(?P<at>(?:by|at|under|on)\s+(?:the|an?)\s+(?!(?:door|way|same|time|left|right)\b)[\w'’-]+)\b", re.I)
ON_ROAD = re.compile(rf"\s+(?:(?:that|which)\s+)?(?:(?:{AT_REST}|is|are)\s+)?(?P<at>(?:{onground.ACROSS})\s+{onground.OF}(?:{onground.ROADS}))\b", re.I)  # "in the middle of the street" is one place, and no middle of a room
STANDS_AT = re.compile(rf"\s*,?\s*(?:(?:that|which)\s+)?(?:{AT_REST}\s+)?(?P<at>(?:in\s+the\s+(?:middle|cent(?:er|re)|corner)(?:\s+of\s+(?:it|the\s+[\w'’-]+))?|(?:before|behind|beside|near|next\s+to|in\s+front\s+of|opposite)\s+(?:the|an?)\s+[\w'’-]+))\b", re.I)


def measured(wish, so_far=()):
    """demands.WHOLE: a thing with its size, "a statue 4 m high", "a pillar twice as tall as a man". Nobody heard the size, and the man of whom it speaks stood in the temple, too"""
    out = []
    for hit in SIZED.finditer(wish):
        what, size = hit["what"], hit["first"] or hit["size"]
        if ON_IT.match(wish, hit.start()):
            continue  # "a pearl as big as a fist on a pedestal" is for raised()
        ready = ""
        try:
            maker.understood(f"{what} {size}")
        except ValueError:
            if not re.search(rf"\b(?:statues?|sculptures?)(?:\s+of\s.+)?$", what, re.I):
                continue  # somebody two meters tall, or a hall of that length: others know them
            ready = f'furnish(area="AREA", what="{what}")'  # "a statue of an eagle as big as a house" was a statue and a house. furnish says what comes near it
        noun = re.split(r"\s+of\s+", what, flags=re.I)[0].split()[-1].lower()
        at = STANDS_AT.match(wish, hit.end())
        how = f'make_thing(what="{what if hit["first"] else f"{what} {size}"}{" " + at["at"] if at else ""}", area="AREA")'
        how = ready or how
        words = what if hit["first"] else what.rstrip(",")
        out.append(Demand(words, "thing", demands.number(words, noun), start=hit.start("what"), how=how))
        out.append(Demand(size, "looks", about=words, start=hit.start("first" if hit["first"] else "size"), how=how))
        if at:
            out.append(Demand(at["at"], "thing", about=words, start=at.start("at"), how=how))
    return out


OURS = ("cracked pillar", "amphora", "drying nets", "skull pole", "octopus idol", "boardwalk", "water lilies", "broken bridge", "shipwreck", "garden bed", "ivy pillar")  # nobody else knows these, so they count wherever they are named
BY_NAME = re.compile(rf"(?<![\w'’-])(?P<what>(?:{demands.FIRST}\s+)?(?:(?!(?:and|or|of|with|in|on|at|by|for|to|the|an?|there|here|is|are|no|tends?|waters?|weeds?|digs?|plants?|sees?|finds?|covers?|search(?:es)?|loots?|explores?|guards?|has|have)\b)[a-z][\w'’-]*\s+){{0,2}}?(?:{'|'.join([*(said.pattern for said, _ in maker.DROWNED), *(recipes.SHAPES[name].words.pattern for name in OURS)])}))(?![\w'’-])", re.I)
# "Vines cover the pillars": it is the pillars that stand there, and on walls the game's own ivy climbs
OVERGROWN = re.compile(r"(?<![\w'’-])(?:(?:thick|green|old|dark|wild)\s+)*(?:ivy|vines|creepers)\s+(?:covers?|climbs?(?:\s+up)?|(?:winds?|twines?|wraps?|curls?)\s+around|grows?\s+(?:on|over|up|around)|hangs?\s+(?:from|on|over)|cling(?:s)?\s+to|on)\s+(?P<it>(?:the|its|some|old|broken|stone|\w+)\s+(?:[\w-]+\s+)?(?:pillars|columns|walls?))\b", re.I)
OURS_THERE = re.compile(rf"(?:(?:that|which)\s+)?(?:{AT_REST}|is\s+(?:stuck|caught|stranded))", re.I)
LIES_THERE = re.compile(rf"\s+(?P<does>{OURS_THERE.pattern})(?![\w'’-])", re.I)
ON_ROCKS = re.compile(r"\s+(?:(?:that|which)\s+)?(?:lies?|lay|rests?|sits?|leans?|is stuck|is caught|hangs?)?\s*(?:on|between|among|against|near)\s+(?P<what>(?:the|some|sharp|black)\s+(?:[\w-]+\s+)?(?:rocks|reefs?|boulders))\b", re.I)
DOING = re.compile(r"\s+(?P<does>(?:still\s+)?(?:holds?|carr(?:y|ies)|bears?|supports?)\s+(?:up\s+)?(?:the|a)\s+(?:roof|ceiling|vault|dome)|(?:leads?|runs?|goes)\s+(?:over|across|through)\s+(?:the|a|some)\s+(?:[\w'’-]+\s+)?(?:ground|earth|mud|marsh|swamp|bog|moor|reeds))\b", re.I)
RAISED = r"(?:(?:stone|marble|old|small|low|high|tall|broken|black|white|round|golden|wooden)\s+)*(?:pedestals?|plinths?)"
LAID = r"(?:(?!(?:and|or|of|with|in|on|at|by|for|that|which|is|are)\b)[\w'’-]+\s+){0,3}?[\w'’-]+"
AS_BIG = r"(?:\s+as\s+(?:big|large|small|round)\s+as\s+(?:an?|the|his|her)\s+[\w'’-]+)?"  # "a pearl as big as a fist"
ON_IT = re.compile(rf"(?<![\w'’-])(?P<what>(?:an?|one|the)\s+{LAID}{AS_BIG})\s+(?:(?:that|which)\s+)?(?:(?:{AT_REST}|is|set|placed)\s+)?(?P<at>(?:up)?on\s+(?P<its>(?:an?|the)\s+{RAISED}))(?![\w'’-])", re.I)
ON_THIS = re.compile(rf"(?<![\w'’-])(?P<at>(?:up)?on\s+(?P<its>(?:an?|the)\s+{RAISED})),?\s+(?:there\s+)?(?:{AT_REST}|is)\s+(?P<what>(?:an?|one|the)\s+{LAID})(?=\s*(?:[.,;:!?\n]|$|(?:and|with|in|that|which)\b))", re.I)


OF_STONE = r"(?:(?:white|black|gr[ae]y|green|red|pale|dark)\s+)?(?:stone|marble|granite|limestone|sandstone|bronze|alabaster|basalt|obsidian|jade|brass|copper|iron|gold(?:en)?|silver)"
BEASTS = r"eagles?|falcons?|ravens?|owls?|wolf|wolves|bears?|bulls?|boars?|dogs?|hounds?|cats?|panthers?|tigers?|leopards?|serpents?|snakes?|stags?|deer|elephants?|fish(?:es)?|swans?|frogs?|toads?|turtles?|rams?|griffins?|gryphons?|sphinx(?:es)?"  # of these we have no shape
WHOM = "|".join(statues.WHO.values())
METAL_FOLK = re.compile(r"(?:gold(?:en)?|silver|copper|brass|bronze|iron)$", re.I)  # "a golden lion" is a lion of that color, and "an iron guard" one of the Iron Guard: only a city's bronze stands on a square
CARVED = re.compile(rf"(?<![\w'’-])(?P<what>(?:(?P<many>{A_FEW})\s+)(?:(?!(?:and|or|of|with|wood|wooden)\b)[a-z][\w'’-]*\s+){{0,2}}?(?P<of>{OF_STONE})\s+(?:(?:winged|old|great|roaring|sleeping|sitting|kneeling|praying|weeping|armou?red)\s+)?(?:(?P<whom>{WHOM})|(?P<beast>{BEASTS})))(?![\w'’-])"
                    rf"(?=\s*(?:[.,;:!?\n)]|$)|\s+(?:and|with|in|on|upon|at|by|before|behind|beside|near|next|to|around|under|over|above|between|opposite|from|that|which|who|is|are|\w+s|[a-z]+ed|stand|guard|flank|watch|look|gaze|sit|lie|kneel|weep|pray|keep|tower|rise|hold|carry)\b)", re.I)  # and no "stone lion inn"
FLANKED = re.compile(r"(?P<does>\b(?:is\s+|are\s+)?(?:flanked|guarded|watched(?:\s+over)?|framed)\s+(?:\w+\s+)?by)\s+$", re.I)
KEEPS = re.compile(r"\s+(?P<does>(?:(?:that|which|who)\s+)?(?:silently\s+)?(?:guards?|flanks?|watch(?:es)?(?:\s+over)?|keeps?\s+watch(?:\s+(?:over|at|by|before))?|weeps?(?:\s+over)?|prays?(?:\s+(?:over|at|before))?|kneels?(?:\s+(?:at|before))?|looks?\s+(?:down\s+)?(?:at|on|over)|gazes?\s+(?:at|over)|towers?\s+over|sits?\s+(?:before|beside|by|at))(?:\s+(?P<its>(?:the|an?|its|their)\s+[\w'’-]+(?:\s+(?:of|to)\s+(?:the\s+)?[\w'’-]+)?))?)(?![\w'’-])", re.I)
ITS_OWN = re.compile(rf"\s+(?:(?:that|which)\s+)?(?:{AT_REST}\s+)?(?P<at>(?:up)?on\s+(?:an?|its|their)\s+{RAISED})(?![\w'’-])", re.I)


def carved_as(what):
    """What to ask for if these words name a figure of stone or metal: "two statues of a lion, of stone" for "two stone lions". None if they name somebody"""
    if not (hit := CARVED.fullmatch(what.strip())) or METAL_FOLK.match(hit["of"]) and (hit["of"].lower() != "bronze" or re.fullmatch("dragons?|wyverns?|drakes?", hit["whom"] or hit["beast"], re.I)):  # a bronze king is a statue, and a bronze dragon lives
        return None
    noun = furniture.one_of((hit["whom"] or hit["beast"]).lower())
    many = demands.number(what, (hit["whom"] or hit["beast"]).lower())
    first = "a statue" if many == 1 else f"{many} statues"
    return f"{first} of {'an' if re.match('(?!uni)[aeiou]', noun) else 'a'} {noun}, of {hit['of'].lower()}"


def carved(wish, so_far=()):
    """demands.WHOLE: "two stone lions guard the gate". They were two lions, who guarded it, and "a bronze king on a pedestal" somebody who had climbed one. A giant or a golem of stone and a bronze dragon live"""
    out = []
    for hit in CARVED.finditer(wish):
        if not (said := carved_as(hit["what"])):
            continue
        end, what = hit.end("what"), hit["what"]
        does, own, at = KEEPS.match(wish, end), ITS_OWN.match(wish, end), STANDS_AT.match(wish, end)
        rows = furniture.IN_ROWS.match(wish, end) if hit["whom"] else None
        where = f" {(rows := re.search(r'in[ ].*', rows[0], re.I | re.S)[0])}" if rows else f", {at['at']}" if at else f", before {does['its']}" if does and does["its"] and not re.search(r"\b(?:watch|look|gaze|tower)", does["does"], re.I) else ""
        how = f'make_thing(what="{said}{where}", area="AREA")' if hit["whom"] else f'furnish(area="AREA", what="{said.partition(" of ")[0]}")'  # of a beast we have no shape
        out.append(Demand(what, "thing", demands.number(what, (hit["whom"] or hit["beast"]).lower()), start=hit.start("what"), how=how))
        if first := FLANKED.search(wish[:hit.start("what")]):
            out.append(Demand(first["does"], "thing", about=what, start=first.start("does"), how=how))
        if rows:
            out.append(Demand(rows, "thing", about=what, start=wish.index(rows, end), how=how))
        elif own:  # each of ours stands on one
            out.append(Demand(own["at"], "thing", about=what, start=own.start("at"), how=how))
        elif at:
            out.append(Demand(at["at"], "thing", about=what, start=at.start("at"), how=how))
        elif does:
            out.append(Demand(does["does"], "thing", about=what, start=does.start("does"), how=how))
    return out


def by_name(wish, so_far=()):
    """demands.WHOLE: what drowned.py builds. "Skulls on poles" were skulls and somebody's poles, and "an idol with the head of an octopus" any idol"""
    out = []
    for hit in OVERGROWN.finditer(wish):
        many = max(2, demands.number(hit["it"], hit["it"].split()[-1].lower()))
        climbs = re.search(r"walls?$", hit["it"], re.I)
        out.append(Demand(hit[0], "thing", 1 if climbs else many, start=hit.start(), how='furnish(area="AREA", what="4 climbing ivy at the walls")' if climbs else f'make_thing(what="{many} pillars covered with ivy", area="AREA")'))
    for hit in BY_NAME.finditer(wish):
        what = hit["what"]
        if any(one.start <= hit.start("what") < one.end for one in out):
            continue
        if any(row.start() <= hit.start("what") < row.end() for row in ROW_OF.finditer(wish)):
            continue  # "two rows of cracked pillars", see lined_up
        if re.search(r"\b(?:tend|water|weed|dig|plant)(?:s|ing)?\s+(?:\w+\s+)?$", wish[:hit.start("what")], re.I):
            continue  # "monks tend herb beds": that is what they do, and wishes/occasions.py has the beds made
        noun = "skulls" if re.match(r"(?:[\w'’-]+\s+){0,3}?skulls\s+(?:\w+\s+)?(?:up)?on", what, re.I) else what.split()[-1].lower()
        try:
            shape = maker.understood(what).shape
        except ValueError:  # "three swamp lilies" may grow anywhere, and nobody has a shape for them
            continue
        if shape == "broken bridge" and re.search(r"\b(?:gorges?|chasms?|canyons?|ravines?|rivers?|streams?|brooks?|abyss|moats?)\b", wish, re.I):
            continue  # that is for the ground to say
        one = shape in ("water lilies", "drying nets") and not re.match(rf"(?:{demands.NUMBER.pattern})\s", what, re.I)
        many = 1 if one else demands.number(what, noun)
        if many == 1 and not one and not re.match(rf"{demands.FIRST}\s", what, re.I) and (furniture.one_of(noun) != noun or noun.endswith("ae")):
            many = 2
        at = STANDS_AT.match(wish, hit.end())
        said = what if re.match(rf"{demands.FIRST}\s", what, re.I) or many < 2 else f"{many} {what}"
        if shape == "shipwreck" and (re.search(r"\b(?:in|inside|into|aboard|on board|through|within|explores?)\s+(?:of\s+)?$", wish[:hit.start("what")], re.I)
                                     or re.search(r"(?:^|[.!?\n])\s*$", wish[:hit.start("what")]) and re.match(r"\s*(?:[.!?\n]|$)", wish[hit.end():]) and wish.strip(" .!?\n") != what):
            continue  # somebody is inside, or it is the first thing that they name: a place, see rooms/sites.py
        if shape == "shipwreck" and not at:
            at, ashore = None, " by the sea" if re.search(r"\b(?:shores?|coasts?|cliffs?|beach(?:es)?|sea|ocean|bay|cove|harbou?r)\b", wish, re.I) else ""
            out.append(Demand(what, "thing", many, start=hit.start("what"), how=f'make_thing(what="{said}{ashore}", area="AREA")'))
            if lies := LIES_THERE.match(wish, hit.end()):
                out.append(Demand(lies["does"], "thing", about=what, start=lies.start("does"), how=out[-1].how))  # or else whoever was named before lies there
            if rocks := ON_ROCKS.match(wish, hit.end()):
                out.append(Demand(rocks["what"], "thing", 2, start=rocks.start("what"), how=f'make_thing(what="some rocks next to the {re.sub(rf"^{demands.FIRST} ", "", what, flags=re.I)}", area="AREA")'))
            continue
        how = f'make_thing(what="{said}{" " + at["at"] if at else ""}", area="AREA")'
        out.append(Demand(what, "thing", many, start=hit.start("what"), how=how))
        if at:
            out.append(Demand(at["at"], "thing", about=what, start=at.start("at"), how=how))
        elif does := DOING.match(wish, hit.end()):
            out.append(Demand(does["does"], "thing", about=what, start=does.start("does"), how=how))  # for whoever looks at it
    return out


IN_VESSELS = re.compile(rf"(?<![\w'’-])(?P<what>(?:{demands.FIRST}\s+)?(?:(?!(?:and|or|of|with|in|on|at|by|for|to|the|an?|(?!glass|brass)[a-z]+s)\b)[a-z][\w'’-]*\s+){{0,2}}?(?P<filled>{filled.SAID.pattern}))", re.I)
PUT_THERE = re.compile(rf"(?:{IS_THERE.pattern}|\b(?:{AT_REST}|sits?)\s+$)", re.I)


def in_vessels(wish, so_far=()):
    """demands.WHOLE: "a bucket of water", "a bowl of soup on the table", "a basket with apples". The water was one of the ground, the soup was left over, and the apples lay beside their basket. What somebody
    carries, stirs or drinks is for whoever hears what people do"""
    out = []
    for hit in IN_VESSELS.finditer(wish):
        what = hit["what"]
        before = wish[:hit.start("what")]
        if not filled.said_in(hit["filled"]) or not PUT_THERE.search(before) or somebody_has(before):
            continue
        noun = hit["vessel"].split()[-1].lower()
        many = demands.number(what[:hit.start("its") - hit.start("what")], noun)
        said = f"{many} {what}" if many > 1 and not re.match(rf"{demands.FIRST}\s", what, re.I) else what
        on = set_on(what, wish, hit.start("what"))
        at = None if on else STANDS_AT.match(wish, hit.end("what")) or BESIDE_IT.match(wish, hit.end("what")) or SAID_FIRST.search(before)
        where = f" {on[0].words[0].lower()}{on[0].words[1:]}" if on else f" {at['at'][0].lower()}{at['at'][1:]}" if at else ""
        how = f'make_thing(what="{said}{where}", area="AREA")'
        out.append(Demand(what, "thing", many, start=hit.start("what"), how=how))
        if on or at:
            out.append(Demand(on[0].words if on else at["at"], "thing", about=what, start=on[0].start if on else at.start("at"), how=how))
    return out


def somebody_has(before):
    """Whether these words end with somebody who has what follows: "a maid with " """
    if not (hit := re.search(r"(?P<who>[a-z'’-]+(?:\s+[a-z'’-]+)?)\s+(?:with|has|have)\s+$", before, re.I)):
        return False
    import people
    who = hit["who"].lower()
    return bool(re.search(r"\b(?:m[ae]n|wom[ae]n|girls?|boys?|child(?:ren)?|lad(?:y|ies)|persons?|people|he|she|they|who)$", who)) or any(re.search(rf"\b(?:{job[0]})$", who, re.I) for job in people.JOBS)


PIECES = r"(?:(?!(?:and|or|of|with|in|on|at|by|for|to|the|an?|rows?|lines?)\b)[\w'’-]+\s+){0,3}?(?!rows?\b|lines?\b)[\w'’-]+s\b(?:\s+of\s+(?:an?|the)\s+(?!row|line)[\w'’-]+)?"  # "six statues of a knight"
LINED = re.compile(rf"(?<![\w'’-])(?P<what>(?:{demands.NUMBER.pattern}|some|several|many)\s+{PIECES})(?={furniture.IN_ROWS.pattern.replace('?P<many>', '?:')})", re.I)  # "six pillars stand in two rows"
ROW_OF = re.compile(rf"(?<![\w'’-])(?P<what>(?:an?|{demands.NUMBER.pattern})\s+(?:(?:long|short|neat|straight)\s+)?(?:rows?|lines?)\s+of\s+{PIECES})(?![\w'’-])(?P<goes>\s+(?:leads?|runs?|goes|go)\s+(?:up\s+)?to\s+(?:the|an?)\s+[\w'’-]+)?", re.I)  # "two rows of four pillars lead to the altar"


def noun_of(words):
    """"statues" of "six statues of a knight", and "pillars" of "two rows of pillars" """
    return re.sub(r"\s+of\s+(?:an?|the)\s+[\w'’-]+$", "", words.lower()).split()[-1]


def has_shape(words):
    return bool(re.search(r"\bstatues? of (?:an?|the) ", words, re.I) and maker.first_of(re.sub(r"^\S+ ", "", words))) or any((hit := [*shape.words.finditer(words.lower())]) and hit[-1].end() == len(words) for shape in recipes.SHAPES.values())


def of_rows(words):
    """Whether these are things that stand in rows by themselves. Seats and desks furnish sets, for somebody looks to the front there, and people stand as they are told"""
    noun = furniture.one_of(noun_of(words))
    return not GROWN.search(noun) and bool(furniture.UPRIGHT.search(words) or has_shape(words)) and not any(
        ask.role in (*furniture.SEATS, "pew", "desk", "bed", "bedroll") for ask in furniture.asked(noun))


def is_furniture(words):
    """Whether furnish has these and sets rows of them: stalls and shelves, but no pillars"""
    return bool(furniture.asked(furniture.one_of(noun_of(words)))) and not (furniture.UPRIGHT.search(words) and has_shape(words))


def lined_up(wish, so_far=()):
    """demands.WHOLE: things in rows. "Two rows of pillars" were two of something, and six pillars "in two rows" stood in a heap"""
    out = []
    for hit in LINED.finditer(wish):
        rows = furniture.IN_ROWS.search(wish, hit.end())
        if of_rows(hit["what"]):
            its = re.search(r"in\b.*", rows[0], re.I | re.S)[0]
            how = f'make_thing(what="{hit["what"]} {its}", area="AREA")'
            if is_furniture(hit["what"]):  # the game's own stand in rows across the room, half of them on each side of the way
                ours = f"{how}\n" if has_shape(hit["what"]) else ""
                how = f'{ours}furnish(area="AREA", what="{its[3:] if re.search(r"^in (?:an?|one|two|three|four|five|six)", its, re.I) else "two rows"} of {hit["what"][0].lower()}{hit["what"][1:]}")'
            out += [Demand(hit["what"], "thing", demands.number(hit["what"], noun_of(hit["what"])), start=hit.start(), how=how), Demand(its, "thing", about=hit["what"], start=rows.end() - len(its), how=how)]
    for hit in ROW_OF.finditer(wish):
        if of_rows(hit["what"]) and not is_furniture(hit["what"]):
            how = f'make_thing(what="{hit["what"]}", area="AREA")'
            out.append(Demand(hit["what"], "thing", demands.number(furniture.in_rows(hit["what"])[0], noun_of(hit["what"])), start=hit.start(), how=how))
            if hit["goes"]:
                out.append(Demand(goes := hit["goes"].strip(), "thing", about=hit["what"], start=hit.end() - len(goes), how=how))  # for whoever looks at it
    return out


def in_line(demand, files, areas):
    """demands.CHECKS: whether what shall stand in rows does so: as many straight lines beside each other as were asked for, each with as many as a row has. Three of six lie on one line in a heap too"""
    whose = demand.about if furniture.IN_ROWS.fullmatch(demand.words) else demand.words if ROW_OF.fullmatch(demand.words) else ""
    if demand.kind != "thing" or not whose or not demand.how or whose == demand.words and is_furniture(whose):
        return None
    words, rows = furniture.in_rows(demand.words if whose == demand.words else f"{whose} {demand.words}")
    noun, many = furniture.one_of(noun_of(words)), demands.number(words, noun_of(words))
    each, best, most = max(2, many // rows), 0, 0  # best: the most full rows seen from any side
    for area in (area for area in areas if f"{area}.git" in files):
        those = [demands.spot(one)[:2] for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if re.search(rf"\b{re.escape(noun)}", creatures.called(one), re.I)]
        most = max(most, len(those))
        for n, (x, y) in enumerate(those):
            for a, b in those[n + 1:]:
                far, full = math.dist((x, y), (a, b)), 0
                off = sorted(((p - x) * (b - y) - (q - y) * (a - x)) / far for p, q in those) if far > 0.3 else []  # how far each is beside this line
                while off:
                    row = [one for one in off if one - off[0] < 0.6]
                    full, off = full + (len(row) >= each), off[len(row):] if len(row) >= each else off[1:]
                best = max(best, full)
    return (MISSING, f"{most} of {many}") if most < many else (THERE, "") if best >= rows else (demands.WRONG, "they stand in no row")


def raised(wish, so_far=()):
    """demands.WHOLE: something on a pedestal. The pedestal itself nobody made, or it stood in one place and the pearl lay in another"""
    out = []
    for hit in (*ON_IT.finditer(wish), *ON_THIS.finditer(wish)):
        try:
            maker.understood(hit["what"])
        except ValueError:
            continue
        if carved_as(hit["what"]):
            continue  # that one has its own, see carved()
        its = re.sub(r"^(?:an?|the)\s+", "", hit["its"], flags=re.I)
        there = re.match("the", hit["its"], re.I)
        how = f'make_thing(what="{hit["what"]} on {"the" if there else "a"} {its}", area="AREA")'  # both are one thing then, unless the pedestal is there
        if not there:
            out.append(Demand(hit["its"], "thing", 1, start=hit.start("its"), how=how))
        out.append(Demand(hit["what"], "thing", 1, start=hit.start("what"), how=how))
        out.append(Demand(re.match(r"\w+", hit["at"])[0], "thing", about=hit["what"], start=hit.start("at"), how=how))
    return out


def as_large(demand, files, areas):
    """demands.CHECKS for what measured() heard: a thing of ours was made from a sentence, which stands in its blueprint. The game's own have the size they have"""
    if demand.kind != "looks" or not re.fullmatch(SIZES, demand.words, re.I):
        return None
    try:
        wanted = maker.understood(f"{demand.about} {demand.words}")
    except ValueError:  # the statue of an eagle, see measured
        return None if re.search(rf"\b(?:{roomsense.NOUN}|towers?|houses?|castles?|streets?|squares?)$", demand.about, re.I) else (MISSING, "the game has none of that size", True)  # rooms are measured by their library
    near = lambda a, b: abs(a - b) <= 0.12 * b
    for made_of in sentences(files, areas):
        with contextlib.suppress(ValueError):
            its = maker.understood(made_of)
            if its.shape == wanted.shape and near(its.size[2], wanted.size[2]) and near(max(its.size[:2]), max(wanted.size[:2])):
                return THERE, ""
    return MISSING, f"no {re.sub(rf'^{demands.FIRST} ', '', demand.about, flags=re.I)} of that size is there", True


STIRRED = re.compile(r"\bstir(?:s|ring)?\s+(?:in\s+)?(?P<what>(?:an?|the|his|her|their)\s+(?:(?!(?:and|or|of|with)\b)[\w'’-]+\s+){0,2}?(?P<pot>cauldron|kettle|vat))\b", re.I)


def played(wish, so_far=()):
    """The piano of "a bard plays the piano" and the palisade of "a camp behind a palisade", if the wish names it nowhere else. These words stay with who hears what the bard does"""
    out, there = [], [one for one in so_far if one.kind == "thing" and NAMED.search(one.words)]
    for hit in NAMED.finditer(wish):
        start = demands.whole(wish, hit.start())
        words = wish[start:hit.end()]
        if (AT_IT.search(wish[:start]) or re.search(r"\b(?:behind|before|inside|within)\s+$", wish[:start], re.I) and re.match(r"an?\s", words, re.I)) and not any(furniture.one_of(words.lower().split()[-1]) in one.words.lower() for one in (*there, *out)):
            one = re.sub(r"^(?:the|his|her|their|its)\s", "a ", words, flags=re.I)
            one = re.sub(r"^a (?=[aeiou])", "an ", one) if re.match(r"a\s", one) else one
            room = IN_ITS_ROOM.match(wish, hit.end())
            out.append(Demand(words, "thing", 1, start=start, how=f'make_thing(what="{one}{f" {room["at"]}" if room else ""}", area="AREA")'))
    for hit in STIRRED.finditer(wish):  # "an apprentice stirs a bubbling cauldron": without one he bent over the books
        if not re.search(rf"\b{hit['pot']}s?\b", f"{wish[:hit.start()]} {wish[hit.end():]}", re.I):
            out.append(Demand(hit["pot"], "thing", 1, start=hit.start("pot"), how=f'furnish(area="AREA", what="a {hit["pot"].lower()}")'))
    return out


RINGED = re.compile(rf"(?:an?|some|{demands.NUMBER.pattern})\s+(?:(?!(?:and|or|of|with|in|on|at|by|for|the|an?)\b)[\w'’-]+,?\s+){{0,3}}?(?:hedge(?:s|rows?)?|fences?|railings?|palisades?|walls?)(?P<with>\s+with\s+{enclosing.UNNAMED})?(?:\s+(?:that\s+)?(?:goes|runs|stands))?(?:\s+all)?\s+a?round\s+(?P<it>it\b|(?:the|an?|his|her|their)\s+(?P<what>(?:(?!(?:and|or|of|with|in|on|at|by|for|that|which|is|where)\b)[\w'’-]+\s+){{0,2}}?[\w'’-]+)(?=\s*(?:$|[.,;:!?\n]|(?:and|or|of|with|in|on|at|by|for|that|which|is|where)\b)))", re.I)
OF_TOWNS = re.compile(r"\b(?:cit(?:y|ies)|castles?|forts?)$", re.I)  # their walls are ground, which villages knows


A_RING = r"(?P<ring>(?:an?|some)\s+(?:(?!(?:and|or|of|with|in|on|at|by|for|the|an?)\b)[\w'’-]+,?\s+){0,3}?(?:hedge(?:s|rows?)?|fences?|railings?|palisades?))"
ITS_PLACE = r"(?P<it>it\b|(?:the|an?|his|her|their)\s+(?P<what>(?:(?!(?:and|or|of|with|in|on|at|by|for|that|which|is|where)\b)[\w'’-]+\s+){0,2}?[\w'’-]+))"
A_WALL = A_RING.replace("palisades?))", "palisades?|walls?))")
RINGS = [re.compile(said, re.I) for said in (  # other ways to say it
    rf"{A_RING}\s+(?:(?:that|which)\s+)?(?:surrounds|encloses|encircles)\s+{ITS_PLACE}(?=\s*(?:$|[.,;:!?\n]|(?:and|with|in|on|at|by|that|which)\b))", rf"{A_RING}\s+(?:(?:that|which)\s+)?closes\s+{ITS_PLACE}\s+in\b",
    rf"\b(?:all\s+)?a?round\s+{ITS_PLACE}\s+(?:runs|goes|stands|is)\s+{A_RING}\b", rf"(?:lies\s+|stands\s+)?\b(?:behind|inside|within)\s+{A_WALL}\b(?P<it>)(?P<what>)")]
PLACE = r"(?:(?:en)?camp(?:ment)?|villages?|hamlets?|settlements?|farms?(?:tead)?|homesteads?|outposts?|gardens?|graveyards?|yards?)"
BEFORE_IT = re.compile(rf"\b(?P<what>{PLACE}|{onground.A_HOUSE})\s+(?:(?:that|which)\s+)?(?:(?:stands?|lies|lie|is|are|sits?)\s+)?$", re.I)  # "a camp behind a palisade", but "a man behind a hedge"
HAS_ONE = re.compile(rf"\b(?P<what>{PLACE})\s+with\s+$", re.I)  # "a village with a palisade": no single piece of it
A_ROW = re.compile(rf"{A_RING}\b", re.I)
WAY_IN = re.compile(rf"\s*,?\s+(?:(?:and|that|which)\s+)?(?:with|has|having)\s+(?P<it>{enclosing.WAY_IN})", re.I)
ITS_WAY_IN = re.compile(rf"(?:^|(?<=[.;!?\n]))\s*(?:(?:the|this)\s+(?:[\w'’-]+\s+){{0,2}}?(?P<noun>hedge|fence|railing|palisade|wall)|it)\s+has\s+(?P<it>{enclosing.WAY_IN})", re.I)
TOWN = re.compile(r"\btowns?$", re.I)  # so are the walls of a town, but not its palisade


def closes(wish, so_far=()):
    """demands.WHOLE: a hedge, a fence or a wall that goes around something: make_thing closes it in and leaves a gap. "It" is what was named last. Where somebody wants the gap, or a gate in it, stands in the call as well"""
    out, hits = [], [*RINGED.finditer(wish), *(hit for ring in RINGS for hit in ring.finditer(wish))]
    for hit in (*hits, *(hit for hit in A_ROW.finditer(wish) if HAS_ONE.search(wish[:hit.start()]) and all(hit.end() <= one.start() or hit.start() >= one.end() for one in hits))):
        around, before = hit.groupdict().get("it"), wish[:hit.start()]
        its = next((one for one in reversed(so_far) if one.kind in ("area", "room", "thing") and not one.about and one.end <= hit.start()), None)
        said = [*re.finditer(r"\b(?:an?|the)\s+(?:[\w'’-]+\s+){0,2}?([\w'’-]+)(?=\s*(?:[.,;:!?\n]|(?:and|with|in|on|at|by|that|which|is|has)\b))", before, re.I)]  # who heard it before may leave it out this time
        if not around:
            place = (HAS_ONE if hit.re is A_ROW else BEFORE_IT).search(before)
            if not place or not re.fullmatch(PLACE, place["what"], re.I) and not re.search(rf"\b(?:towns?|city|{PLACE})\b", before[:place.start()], re.I):  # the house itself may be the area, with nothing outside of it
                continue
            what = place["what"].lower()
        else:
            what = hit["what"] or (its.words.split()[-1].lower() if its else said[-1][1].lower() if said else "")
        if not what or OF_TOWNS.search(what) or TOWN.search(what) and re.search(r"walls?\b", hit[0], re.I):
            continue
        ring = hit["ring"] if hit.re is not RINGED else hit[0]
        noun = re.sub(r"(?:rows?|s)$", "", [*re.finditer(r"hedge\w*|fences?|railings?|palisades?|walls?", ring, re.I)][0][0].lower())
        goes = f"{hit[0][:hit.start('it') - hit.start()].replace(hit['with'] or '', '')}the {what}" if hit.re is RINGED else f"{ring} around the {what}"
        way = hit.re is RINGED and hit["with"] and WAY_IN.match(wish, hit.start("with")) or WAY_IN.match(wish, hit.end()) or next((one for one in ITS_WAY_IN.finditer(wish, hit.end()) if (one["noun"] or noun).lower() == noun), None)
        side = f" with a gap in the {way['side'].lower()}" if way and way["side"] else ""
        call = f'make_thing(what="{goes[0].lower()}{goes[1:]}{side}", area="AREA")'
        out.append(Demand(hit[0], "thing", 1, start=hit.start(), how=call))
        if way:
            if way["what"].lower().startswith("gat"):
                low = bool(noun in ("fence", "railing") or re.search(r"\blow\b", ring, re.I))
                look = re.sub(r"\bopen\s+", "", way["how"], flags=re.I) or ("iron " if noun in ("wall", "railing") else "wooden ")
                call += f', then make_thing(what="{"a low" if low else "an"} open {look}gate in the gap of the {noun}{side.removeprefix(" with a gap")}", area="AREA")'
            begins = way.start("it") if way.re is WAY_IN else way.start() + len(way[0]) - len(way[0].lstrip())  # "the palisade" of the next sentence is no second one
            out.append(Demand(wish[begins:way.end()], "looks", about=f"the {noun}", start=begins, how=call))
    return out


def opened(demand, files, areas):
    """demands.CHECKS: whether a ring has its gap on the side that was named, and a gate in it"""
    if demand.kind != "looks" or not (noun := re.fullmatch(r"the (hedge|fence|railing|palisade|wall)", demand.about)) or not (way := re.search(rf"{enclosing.WAY_IN}$", demand.words, re.I)):
        return None
    found, gates, haks = [], [], tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()
    for area in (area for area in areas if f"{area}.git" in files):
        some = [(creatures.called(one), one) for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or ()]
        ring = [one for name, one in some if re.search(rf"\b{noun[1]}", name, re.I)]
        found += [(area, *one) for one in onground.gaps_of(ring, haks)]
        gates += [(area, demands.spot(one)[:2]) for name, one in some if re.search(r"\bgate", name, re.I)]
    if not found:
        return MISSING, f"no {noun[1]} with a gap goes around anything", True
    if way["side"]:
        found = [one for one in found if one[3] == way["side"].lower()]
        if not found:
            return WRONG, f"its gap is not in the {way['side'].lower()}"
    if way["what"].lower().startswith("gat") and not any(area == its and math.dist(at, (x, y)) < 1 for area, at in gates for its, x, y, *_ in found):
        return MISSING, "no gate stands in the gap", True
    return THERE, ""


def floats(demand, files, areas):
    """demands.CHECKS: whether a boat lies on water. No room is called "the stream", and the ground under it is no water where a lake is deep"""
    if demand.kind != "thing" or not demand.about or not BOAT.search(demand.about) or not re.match(r"\s*(?:[a-z]+\s+)?(?:in|on)\s+(?:the|an?)\s+(?:lake|pond|stream|river|brook|creek|sea|water)\b", demand.words, re.I):
        return None
    those = demands.meant(demand.about, files, areas)
    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
    seen = sum(bool(one.get("Building")) or plan.ground(area).surface(*demands.spot(one)[:2], walk.lakes) is not None for area, one in those)
    return (THERE, "", demand.how) if seen >= demand.many else (WRONG, f"{seen} of {demand.many} are on water", demand.how) if those else (MISSING, f"no {demand.about} there", demand.how)


BOAT = re.compile(r"\b(?:boats?|ships?|rowboats?|dingh(?:y|ies)|canoes?)$", re.I)


def kind_of_tree(words):
    """The name of its shape, or "" for a bush. "An apple tree" holds the words of "a tree", too"""
    return max(((len(hit[0]), name) for name, shape in recipes.SHAPES.items() if shape.build.__module__ in ("grown", "greens") and (hit := shape.words.search(words))), default=(0, ""))[1]


def lit(entry, haks):
    """Whether something shines: by the table of the game or of a hak, or by its own name"""
    rows = walk.column("placeables", "LightColor", haks)
    row = int(entry.get("Appearance", -1))
    return 0 <= row < len(rows) and rows[row] not in (None, "", "****") or bool(GLOWING.search(creatures.called(entry)))


def roasts(demand, files, areas):
    """demands.CHECKS, before those that look for what these words end with: any campfire was a boar on a spit over the fire"""
    if demand.kind != "thing" or demand.about or not re.fullmatch(rf"(?:{demands.FIRST}\s+)?(?:[\w-]+\s+)?{ON_A_SPIT}", demand.words, re.I):
        return None
    return (THERE, "") if "roasting spit" in {*shapes_made(files, areas)} else (MISSING, "no spit there")


def checks(demand, files, areas):
    areas = [area for area in areas if f"{area}.git" in files]
    if demand.kind == "looks" and GLOWING.fullmatch(demand.words):
        those = [one for _, one in demands.meant(demand.about, files, areas)] + [one for shape in shapes_of(demand.about) for one in named(shape, files, areas)]
        haks = tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()
        return (MISSING, "nothing there is one") if not those else (THERE, "") if any(lit(one, haks) for one in those) else (demands.WRONG, "none of them gives light")
    if demand.kind == "thing" and demand.about and re.fullmatch(r"(?:up)?on", demand.words, re.I) and (up := re.match(r'make_thing\(what="(?P<what>.+) on (?:the|a) (?P<its>[^"]+)", area', demand.how)) and re.fullmatch(RAISED, up["its"], re.I):
        noun = furniture.one_of(demand.about.lower().split(" as ")[0].split()[-1])
        have = any(re.search(rf"\b{re.escape(noun)}s?\b.* on ", creatures.called(one), re.I) for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or ())
        return (THERE, "") if have else None  # it may lie on one that was there before
    if demand.kind == "thing" and demand.about and OURS_THERE.fullmatch(demand.words) and (hit := BY_NAME.fullmatch(demand.about)):  # "a shipwreck lies": it does, if there is one
        have = any(maker.understood(hit["what"]).shape == its for its in shapes_made(files, areas))
        return (THERE, "") if have else (MISSING, f"no {demand.about} there")
    if demand.kind == "thing" and demand.about and (does := KEEPS.fullmatch(f" {demand.words}")) and (does["its"] or "it").lower() == "it":  # "two suits of armor guard it": who is there does
        those = {maker.understood(said).shape} if (said := carved_as(demand.about)) else {shape.name for shape in shapes_of(demand.about)}
        return None if not those else (THERE, "") if those & {*shapes_made(files, areas)} else (MISSING, f"no {demand.about} there")
    if demand.kind != "thing" or demand.about or not demand.many:
        return None
    if (said := carved_as(demand.words)) and demand.how.startswith("make_thing("):
        its_noun = said.split(",")[0].split()[-1]  # the game has a few of its own, and their names say whom they show
        games = sum(bool(re.search(rf"\b{re.escape(its_noun)}", called, re.I) and re.search(r"\bstatue|\bstone|\bsculpture", called, re.I)) for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () for called in [creatures.called(one)])
        have = max(games, sum(maker.understood(said).shape == its for its in shapes_made(files, areas)))
        return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many}")
    if (up := re.match(r'make_thing\(what="(?P<what>.+) on (?:the|a) (?P<its>[^"]+)", area', demand.how)) and re.fullmatch(RAISED, up["its"], re.I):
        noun = re.sub(r"s$", "", demand.words.lower().split()[-1])
        have = sum(bool(re.search(rf"\b{re.escape(noun)}", made_of, re.I)) for made_of in sentences(files, areas))
        return (THERE, "") if have else (MISSING, "0 of 1")
    if over := OVERGROWN.fullmatch(demand.words):
        have = sum(map(len, (named(recipes.SHAPES["ivy pillar"], files, areas), [one for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if re.search(r"\bivy\b", creatures.called(one), re.I)])))
        return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many}: {over['it']} with something that grows on them")
    if hit := BY_NAME.fullmatch(demand.words):
        have = sum(maker.understood(hit["what"]).shape == its for its in shapes_made(files, areas))
        return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many}")
    own = {*madeof.named(demand.words).values()}
    right = lambda one: not any(madeof.is_other(str(one.get("TemplateResRef", "")), what) for what in own)  # the game's chest is of wood, and no iron one
    if not (shapes := shapes_of(demand.words)):
        if not demand.how.startswith("make_thing(") or not (noun := re.sub(r"s$", "", demand.words.lower().split()[-1])):
            return None
        have = sum(bool(re.search(rf"\b(?:may)?{re.escape(noun)}", creatures.called(one), re.I)) for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if right(one))
        return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many}")
    have = max(sum(map(right, named(shape, files, areas))) for shape in shapes)
    return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many}")


def closed_in(demand, files, areas):
    """demands.CHECKS, before those that look for one thing of that name: whether pieces of it stand all around what these words name"""
    if demand.kind != "thing" or not demand.many or not (ring := RINGED.fullmatch(demand.words) or next((hit for some in (*RINGS, *[A_ROW] * (' around the ' in demand.how)) if (hit := some.fullmatch(demand.words))), None)):
        return None
    noun = re.sub(r"(?:rows?|s)$", "", re.search(r"hedge\w*|fences?|railings?|palisades?|walls?", ring[0], re.I)[0].lower())
    what = re.search(r"\baround (?:the )?([^\"]+)\"", demand.how)
    said, rings, pieces = what[1] if what else "", [], 0
    for area in (area for area in areas if f"{area}.git" in files):
        left = [demands.spot(one)[:2] for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if re.search(rf"\b{noun}", creatures.called(one), re.I)]
        pieces = max(pieces, len(left))
        for row in enclosing.rows(left):
            (low_x, high_x), (low_y, high_y) = ((min(spot[n] for spot in row), max(spot[n] for spot in row)) for n in (0, 1))
            if len(row) > 3 and min(high_x - low_x, high_y - low_y) > 3:
                rings.append((area, low_x, low_y, high_x, high_y))
    if enclosing.SETTLED.fullmatch(said) and pieces > 2:
        return THERE, ""  # roads go through it, and trees and rocks may close half of it
    if not rings:
        return MISSING, f"no {noun} goes all around anything", True
    those = [(area, *demands.spot(one)[:2]) for area, one in demands.meant(said, files, areas) if {"X", "XPosition"} & {*one}] if said else []
    if those and not any(area == its and a < x < c and b < y < d for its, x, y in those for area, a, b, c, d in rings):
        return MISSING, f"the {noun} goes around something else", True
    return THERE, ""


def shapes_made(files, areas):
    """The shape of each thing of ours that stands there"""
    for made_of in sentences(files, areas):
        with contextlib.suppress(ValueError):
            yield maker.understood(made_of).shape


FIRES = "|".join(recipes.SHAPES[name].words.pattern for name in ("brazier", "campfire", "lamp post", "lantern", "torch", "candle", "candelabra"))
IN_COLOR = re.compile(rf"(?<![\w'’-])(?P<what>{A_FEW}\s+(?:[a-z-]+\s+){{0,2}}?(?:{FIRES}))\s+(?P<does>(?:(?:that|which)\s+)?(?:burns?|glows?|shines?|flickers?|burning|glowing)\s+(?:in\s+)?(?:an?\s+)?(?:(?:pale|dark|bright|cold)\s+)?(?P<color>{demands.SHADES})|with\s+(?:an?\s+)?(?P<with>{demands.SHADES})\s+(?:flames?|fires?|lights?))(?![\w'’-])", re.I)


def burning(wish, so_far=()):
    """demands.WHOLE: "four candles burn blue". They were candles like any other, for nobody heard in which color they burn, and the game has only yellow flames"""
    out = []
    for hit in IN_COLOR.finditer(wish):
        what, color = hit["what"], (hit["color"] or hit["with"]).lower()
        how = f'make_thing(what="{what} with {color} flames", area="AREA")'
        out.append(Demand(what, "thing", demands.number(what, what.split()[-1].lower()), start=hit.start("what"), how=how))
        out.append(Demand(hit["does"], "looks", about=what, start=hit.start("does"), how=how))
    return out


def burns_so(demand, files, areas):
    """demands.CHECKS for the color of a fire: it stands in the sentence that the thing was made from"""
    if demand.kind != "looks" or not (hit := IN_COLOR.fullmatch(f"{demand.about} {demand.words}")):
        return None
    color, shape = (hit["color"] or hit["with"]).lower(), maker.understood(demand.about).shape
    for made_of in sentences(files, areas):
        with contextlib.suppress(ValueError):
            if (its := maker.understood(made_of)).shape == shape and re.search(rf"\b{color}\b", its.light):
                return THERE, ""
    return WRONG, f"{demand.about}: none of them burns {color}"


def sentences(files, areas):
    """What each thing of ours that stands there was made from, as its blueprint says"""
    for area in areas:
        for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or ():
            code = f"{str(one.get('TemplateResRef', '')).lower()}.utp"
            if code in files and (made_of := footprint.wish_in(demands.opened(files[code]).get("Comment", ""))):
                yield made_of


def shapes_of(words):
    return [shape for shape in (*KNOWN.values(), *(recipes.SHAPES[name] for name in (*ANYWHERE, *OURS))) if (hit := [*shape.words.finditer(words.lower())]) and hit[-1].end() == len(words)]


def named(shape, files, areas):
    return [one for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if shape.words.search(creatures.called(one).lower())]
