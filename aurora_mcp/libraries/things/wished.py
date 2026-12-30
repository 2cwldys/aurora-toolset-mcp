"""Tools and pieces of nature in a wish that no furniture word and no palette knows, such as picks, shovels and ore, and things that glow: for demands.HEARS and demands.CHECKS. The shapes of recipes.py
are the words. Furniture and all that the palette has, the library rooms hears"""
import contextlib
import math
import re

import creatures
import demands
import furniture
import recipes
import walk
import whereto
from demands import MISSING, THERE, Demand
from shelf import bench

KNOWN = {name: shape for name, shape in recipes.SHAPES.items() if shape.group in ("tools", "nature") and shape.build.__module__ not in ("handy", "grown", "stately", "statues", "tales") or name in ("hammock", "painted scenery", "snowman")}  # words such as "ring", "market" or "steps" mean too much else, and so do those of handy.py: "she saw a boat". A list of things names them, see listed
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


GROWN = re.compile(r"(?<!shoe )(?<!coat )(?:trees?|bush(?:es)?)$", re.I)  # there is no shape for them, but the game has some


TICKS = re.compile(rf"(?<![\w'’-])(?P<what>(?:{demands.FIRST}\s+)?(?:(?!(?:and|or|of|with|in|on|at|by|for|to|the|an?)\b)[a-z][\w'’-]*\s+){{0,2}}clocks?)\s+(?:(?:is|are)\s+)?(?:\w+ly\s+)?(?:tick(?:s|ing)?|chim(?:es?|ing))\b(?:\s+(?:\w+ly|away))?"
                   r"(?:\s+(?P<at>(?:on|at|against|near)\s+(?:the|an?)\s+wall)\b)?", re.I)
CLOCK = re.compile(r"\bclocks?\b", re.I)


TRIMMED = re.compile(rf"\s+(?P<with>with\s+(?:(?:{demands.SHADES})(?:\s*,\s*|\s+and\s+)){{0,3}}(?:(?!(?:and|or|the|his|her)\b)[\w-]+\s+){{0,2}}(?:ribbons?|bands?|straps?|hinges?|fittings?|carvings?|runes?|stripes?|spikes?|studs?|handles?|wheels?))\b", re.I)  # what belongs to it


SET_ON = re.compile(rf"\s+(?:{AT_REST}\s+|(?:is|are)\s+)?(?P<at>(?:on|upon|on top of)\s+(?:the|an?|his|her|their)\s+{whereto.TOPS})\b", re.I)


SET_FIRST = re.compile(rf"(?:^|[.;,:!?\n]|\b(?:and|while|but)\b)\s*(?P<at>(?:on|upon|on top of)\s+(?:the|an?|his|her|their)\s+{whereto.TOPS})\s*,?\s+(?:there\s+)?{furniture.AT_REST}\s+{furniture.LISTED}", re.I)  # "On the shelf stands an owl"


def on_top(wish, start, end):
    """The match for what something stands on whose name is there in the wish, or None"""
    return SET_ON.match(wish, end) or SET_FIRST.search(wish[:start])


def set_on(words, wish, start):
    """"On the shelf" as a wish of its own, for what stands there: [Demand]. start: where these words begin in the wish"""
    end = start + len(words)
    at = on_top(wish, start, end)
    laid = None if at else furniture.laid(wish, start, end)
    return [Demand(at["at"], "thing", about=words, start=at.start("at"), how=made(words, wish, end))] if at else [Demand(laid[0], "thing", about=words, start=laid[1])] if laid else []


def trimmings(words, wish, end):
    """"With red and white ribbons" in one piece, for whoever looks at it: the call has these words, and no file tells their colors"""
    return [Demand(hit["with"], "thing", about=words, start=hit.start("with"))] if (hit := TRIMMED.match(wish, end)) else []


def made(words, wish, end):
    """The call that makes what these words name, with their number and with its trimmings, which stand behind them. end: where the words end in the wish"""
    trimmed, noun, said = TRIMMED.match(wish, end), words.split()[-1], words
    if not re.match(rf"{demands.FIRST}\s", words, re.I) and furniture.one_of(noun.lower()) != noun.lower():
        words = f"{demands.number(words, noun.lower())} {words}"  # "scarecrows" are two at least
    at = on_top(wish, end - len(said), end)
    laid = None if at else furniture.laid(wish, end - len(said), end)
    words = re.sub(r"\b(clocks?)$", r"mantel \1", words, flags=re.I) if at else words  # the other one is as tall as a man
    where = f' {at["at"][0].lower()}{at["at"][1:]}' if at else f" {laid[0][0].lower()}{laid[0][1:]}" if laid else ""
    how = f'make_thing(what="{words}{" " + trimmed["with"] if trimmed else ""}{where}", area="AREA")'
    return f'furnish(area="AREA", what="{words}{where}")\n{how}' if GROWN.search(words) and kind_of_tree(words) in ("", "tree", "bare tree") else how  # an apple tree is none of the game's own


def hears(wish, so_far=()):
    out = played(wish, so_far)
    taken = [(one.start, one.end) for one in so_far if one.kind and not (one.kind == "thing" and not one.about and (one.how.startswith("make_thing(") or GROWN.search(one.words)) or one.kind == "thing" and SAID.fullmatch(one.words.split()[-1]) or one.kind == "looks" and GLOWING.fullmatch(one.words))]
    for hit in SAID.finditer(wish):
        if re.search(r"\b(?:one|he|she|it|who|that|and)\s+$", wish[:hit.start()], re.I) and hit[0].lower().endswith("s") and re.match(r"\s+(?:the|an?|his|her|their|some|coal|earth|sand|snow|dirt|dung|wood|grain|wheat|ore|gravel)\b", wish[hit.end():], re.I):
            continue  # "one shovels coal" has a shovel in no other way than in their hands
        start = demands.whole(wish, hit.start())
        if all(hit.end() <= a or start >= b for a, b in taken) and not REFERS.search(wish[:hit.start()]):
            words = wish[start:hit.end()]
            taken.append((start, hit.end()))
            if not any(one.start == start and one.kind == "thing" and one.words == words for one in so_far if "furnish" in one.how):  # that one was heard by somebody who can furnish with it
                out.append(Demand(words, "thing", 1 if hit[0].lower() in ("ore", "firewood", "lumber") else demands.number(words, hit[0].lower()), start=start, how=made(words, wish, hit.end())))
                out += [*set_on(words, wish, start), *trimmings(words, wish, hit.end())]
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


def no_thing(words, worn=True):
    """Whether somebody with a trade is meant, or a place: a trader in a list is made by others, or somebody else is called so"""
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
        at = some.start("list")
        for part in re.split(r"(,|\band\b|(?<=hall) with\b|(?<=room) with\b|(?<=yard) with\b|(?<=house) with\b|(?<=field) with\b|(?<=garden) with\b|(?<=square) with\b|(?<=cellar) with\b)", some["list"]):  # "a hall with a stage"
            start, at = at, at + len(part)
            if not (hit := PIECE.match(part)):
                continue
            words, a = hit["what"], start + hit.start("what")
            many = re.match(rf"{demands.FIRST}\s", words, re.I)
            if (many or re.search(r"[^s]s$", words)) and len(words.split()) > bool(many) and not NO_THING.search(words) and not DOES.search(words) and not no_thing(words, plain) and not re.match(r"(?:the|his|her|their|its|my|our|both|another|one)\b", words, re.I) and all(a + len(words) <= x or a >= y for x, y in taken):
                taken = [*taken, (a, a + len(words))]
                out.append(Demand(words, "thing", demands.number(words, words.split()[-1].lower()), start=a, how=made(words, wish, a + len(words))))
                out += [*set_on(words, wish, a), *trimmings(words, wish, a + len(words))]
    return out


TREES = re.compile("|".join(shape.words.pattern for name, shape in recipes.SHAPES.items() if shape.build.__module__ == "grown" and "tree" in name), re.I)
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


ANYWHERE = ("grand piano", "piano", "organ", "market cross", "palisade")  # words that mean nothing else, so they are heard outside of a list, too
ON_POSTS = r"\s+(?:on|with|between)\s+(?:[\w'’-]+\s+){0,2}(?:posts|poles)\b"
A_SHADE = rf"\b(?:(?:palm(?:[- ](?:roofed|leaf|thatched))?|thatched|straw|reed)\s+)?(?:sun ?(?:shades?|sails?)|awnings?|(?<=roofed\s)shades?|(?<=thatched\s)shades?|shades?(?={ON_POSTS}))\b(?:{ON_POSTS})?"  # no "canopy": that one is of leaves or of stars
FULL_OF = r"(?:(?:half\s+)?(?:full|filled|loaded|laden|heaped|piled(?:\s+high)?)\s+)?(?:of|with)"
LADEN = (rf"\b(?:carts?|wagons?)\s+{FULL_OF}\s+(?:fresh\s+|dry\s+|yellow\s+)?(?:hay|straw)\b|\b(?:barrels?|casks?|kegs?)\s+{FULL_OF}\s+(?:(?!(?:the|an?|his|her|their)\b)[\w-]+\s+)?(?:beer|ale|wine|mead|cider|rum|brandy|water|oil|apples|fish|herrings?|salt|tar|gunpowder)\b"
         rf"|\b(?:sacks?|crates?)\s+{FULL_OF}\s+(?:(?!(?:the|an?|his|her|their)\b)[\w-]+\s+)?(?:grain|flour|corn|wheat|potatoes|onions|apples|fish|coal|salt|sugar|spices|vegetables|bottles)\b")  # "a cart with hay" was a cart and a heap of hay, and of "a barrel of beer" the beer was left over
NAMED = re.compile("|".join((*(recipes.SHAPES[name].words.pattern for name in ANYWHERE), A_SHADE, LADEN)), re.I)
BEHIND_IT = re.compile(rf"\s+(?:(?:that|which)\s+)?(?:(?:{AT_REST}|is|are)\s+)?(?P<at>(?:(?:{furniture.NEXT_TO}|beside|next to|close to|by|near|behind|before|in front of|at)\s+(?:the|an?)\s+(?:[\w-]+\s+){{0,2}}?[\w-]+|in\s+(?:the|an?)\s+(?:[\w-]+\s+)?(?:corner|middle|cent(?:er|re))))(?=\s*(?:$|[.,;:!?\n]|(?:and|while|but)\b))", re.I)
IS_THERE = re.compile(r"(?:^|[.,;:!?\n]|\b(?:and|with|has|have|there (?:is|are|stands?)|stands?|(?<=[a-z] )between|a?round (?:it|the [\w'’-]+) (?:runs|goes)))\s*$", re.I)  # not "the heart is an organ" or "he builds an organ"
AT_IT = re.compile(r"\b(?:play(?:s|ing)?(?: on)?|(?:sit(?:s|ting)?|waits?|stands?|sings?|practices?) (?:at|by|beside|near|behind)|leans? (?:on|against|over)|in the shade of|under|beneath|below)\s+$", re.I)  # "a bard plays the piano": then one has to be there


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
        first = re.match(r"the\s", words, re.I) and not re.search(r"\w", re.split(r"[.!?\n]", wish[:start])[-1]) and not NAMED.search(wish[:start])  # "The market cross stands in the middle"
        if (re.match(rf"{A_FEW}\s", words, re.I) or first) and IS_THERE.search(wish[:start]):
            how, at = made(words, wish, hit.end()), BEHIND_IT.match(wish, hit.end())
            how = how.replace(f'{words}"', f'{words} {at["at"]}"', 1) if at else how
            out += [Demand(words, "thing", demands.number(bare := re.sub(rf"{ON_POSTS}$", "", words, flags=re.I), bare.split()[-1].lower()), start=start, how=how), *([Demand(at["at"], "thing", about=words, start=at.start("at"), how=how)] if at else set_on(words, wish, start))]
            if ring := re.match(r"\s+(?P<at>(?:all\s+)?a?round\s+(?:it|(?:the|an?)\s+[\w'’-]+))\b", wish[hit.end():], re.I):  # of a whole village: no call goes around that, and one piece is no ring
                out.append(Demand(ring["at"], "thing", about=words, start=hit.end() + ring.start("at")))
    return out


def played(wish, so_far=()):
    """The piano of "a bard plays the piano" and the palisade of "a camp behind a palisade", if the wish names it nowhere else. These words stay with who hears what the bard does"""
    out, there = [], [one for one in so_far if one.kind == "thing" and NAMED.search(one.words)]
    for hit in NAMED.finditer(wish):
        start = demands.whole(wish, hit.start())
        words = wish[start:hit.end()]
        if (AT_IT.search(wish[:start]) or re.search(r"\b(?:behind|before|inside|within)\s+$", wish[:start], re.I) and re.match(r"an?\s", words, re.I)) and not any(furniture.one_of(words.lower().split()[-1]) in one.words.lower() for one in (*there, *out)):
            one = re.sub(r"^(?:the|his|her|their|its)\s", "a ", words, flags=re.I)
            one = re.sub(r"^a (?=[aeiou])", "an ", one) if re.match(r"a\s", one) else one
            out.append(Demand(words, "thing", 1, start=start, how=f'make_thing(what="{one}", area="AREA")'))
    return out


RINGED = re.compile(rf"(?:an?|some|{demands.NUMBER.pattern})\s+(?:(?!(?:and|or|of|with|in|on|at|by|for|the|an?)\b)[\w'’-]+,?\s+){{0,3}}?(?:hedge(?:s|rows?)?|fences?|railings?|palisades?|walls?)(?:\s+(?:that\s+)?(?:goes|runs|stands))?(?:\s+all)?\s+a?round\s+(?P<it>it\b|(?:the|an?|his|her|their)\s+(?P<what>(?:(?!(?:and|or|of|with|in|on|at|by|for|that|which|is|where)\b)[\w'’-]+\s+){{0,2}}?[\w'’-]+)(?=\s*(?:$|[.,;:!?\n]|(?:and|or|of|with|in|on|at|by|for|that|which|is|where)\b)))", re.I)
OF_TOWNS = re.compile(r"\b(?:villages?|towns?|cit(?:y|ies)|castles?|forts?|hamlets?|settlements?|camps?)$", re.I)  # their walls are ground, which villages knows


A_RING = r"(?P<ring>(?:an?|some)\s+(?:(?!(?:and|or|of|with|in|on|at|by|for|the|an?)\b)[\w'’-]+,?\s+){0,3}?(?:hedge(?:s|rows?)?|fences?|railings?|palisades?))"
ITS_PLACE = r"(?P<it>it\b|(?:the|an?|his|her|their)\s+(?P<what>(?:(?!(?:and|or|of|with|in|on|at|by|for|that|which|is|where)\b)[\w'’-]+\s+){0,2}?[\w'’-]+))"
RINGS = [re.compile(said, re.I) for said in (  # other ways to say it
    rf"{A_RING}\s+(?:(?:that|which)\s+)?(?:surrounds|encloses|encircles)\s+{ITS_PLACE}(?=\s*(?:$|[.,;:!?\n]|(?:and|with|in|on|at|by|that|which)\b))", rf"{A_RING}\s+(?:(?:that|which)\s+)?closes\s+{ITS_PLACE}\s+in\b",
    rf"\b(?:all\s+)?a?round\s+{ITS_PLACE}\s+(?:runs|goes|stands|is)\s+{A_RING}\b", rf"(?:lies\s+|stands\s+)?\b(?:behind|inside|within)\s+{A_RING}\b(?P<it>)(?P<what>)")]
BEFORE_IT = re.compile(r"\bcamp\s+$", re.I)  # "a camp behind a palisade", but "a man behind a hedge"
CAMP = re.compile(r"\bcamps?$", re.I)  # no ground of the game has a palisade around a camp


def closes(wish, so_far=()):
    """demands.WHOLE: a hedge, a fence or a wall that goes around something: make_thing closes it in and leaves a gap. "It" is what was named last"""
    out = []
    for hit in (*RINGED.finditer(wish), *(hit for ring in RINGS for hit in ring.finditer(wish) if hit["it"] or BEFORE_IT.search(wish[:hit.start()]))):
        its = next((one for one in reversed(so_far) if one.kind in ("area", "room", "thing") and not one.about and one.end <= hit.start()), None)
        said = [*re.finditer(r"\b(?:an?|the)\s+(?:[\w'’-]+\s+){0,2}?([\w'’-]+)(?=\s*(?:[.,;:!?\n]|(?:and|with|in|on|at|by|that|which|is|has)\b))", wish[:hit.start()], re.I)]  # who heard it before may leave it out this time
        what = hit["what"] or "camp" * (hit["it"] == "") or (its.words.split()[-1].lower() if its else said[-1][1].lower() if said else "")
        if not what or OF_TOWNS.search(what) and not (CAMP.search(what) and re.search(r"palisades?|fences?", hit[0], re.I)):
            continue
        goes = f"{hit[0][:hit.start('it') - hit.start()]}the {what}" if hit.re is RINGED else f"{hit['ring']} around the {what}"
        out.append(Demand(hit[0], "thing", 1, start=hit.start(), how=f'make_thing(what="{goes[0].lower()}{goes[1:]}", area="AREA")'))
    return out


def kind_of_tree(words):
    """The name of its shape, or "" for a bush. "An apple tree" holds the words of "a tree", too"""
    return max(((len(hit[0]), name) for name, shape in recipes.SHAPES.items() if shape.build.__module__ == "grown" and (hit := shape.words.search(words))), default=(0, ""))[1]


def lit(entry, haks):
    """Whether something shines: by the table of the game or of a hak, or by its own name"""
    rows = walk.column("placeables", "LightColor", haks)
    row = int(entry.get("Appearance", -1))
    return 0 <= row < len(rows) and rows[row] not in (None, "", "****") or bool(GLOWING.search(creatures.called(entry)))


def checks(demand, files, areas):
    areas = [area for area in areas if f"{area}.git" in files]
    if demand.kind == "looks" and GLOWING.fullmatch(demand.words):
        those = [one for _, one in demands.meant(demand.about, files, areas)] + [one for shape in shapes_of(demand.about) for one in named(shape, files, areas)]
        haks = tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()
        return (MISSING, "nothing there is one") if not those else (THERE, "") if any(lit(one, haks) for one in those) else (demands.WRONG, "none of them gives light")
    if demand.kind != "thing" or demand.about or not demand.many:
        return None
    if not (shapes := shapes_of(demand.words)):
        if not demand.how.startswith("make_thing(") or not (noun := re.sub(r"s$", "", demand.words.lower().split()[-1])):
            return None
        have = sum(bool(re.search(rf"\b(?:may)?{re.escape(noun)}", creatures.called(one), re.I)) for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or ())
        return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many}")
    have = max(len(named(shape, files, areas)) for shape in shapes)
    return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many}")


NEXT = 4.6  # meters from the middle of one piece of a hedge to that of the next one, at most: over the gap it is more


def closed_in(demand, files, areas):
    """demands.CHECKS, before those that look for one thing of that name: whether pieces of it stand all around what these words name"""
    if demand.kind != "thing" or not demand.many or not (ring := RINGED.fullmatch(demand.words) or next((hit for some in RINGS if (hit := some.fullmatch(demand.words))), None)):
        return None
    noun = re.sub(r"(?:rows?|s)$", "", re.search(r"hedge\w*|fences?|railings?|palisades?|walls?", ring[0], re.I)[0].lower())
    what = re.search(r"\baround (?:the )?([^\"]+)\"", demand.how)
    said, rings = what[1] if what else "", []
    for area in (area for area in areas if f"{area}.git" in files):
        left = [demands.spot(one)[:2] for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if re.search(rf"\b{noun}", creatures.called(one), re.I)]
        while left:
            row = [left.pop()]
            for one in row:
                near = [spot for spot in left if math.dist(one, spot) < NEXT]
                left = [spot for spot in left if spot not in near]
                row += near
            (low_x, high_x), (low_y, high_y) = ((min(spot[n] for spot in row), max(spot[n] for spot in row)) for n in (0, 1))
            if len(row) > 3 and min(high_x - low_x, high_y - low_y) > 3:
                rings.append((area, low_x, low_y, high_x, high_y))
    if not rings:
        return MISSING, f"no {noun} goes all around anything", True
    those = [(area, *demands.spot(one)[:2]) for area, one in demands.meant(said, files, areas) if {"X", "XPosition"} & {*one}] if said else []
    if those and not any(area == its and a < x < c and b < y < d for its, x, y in those for area, a, b, c, d in rings):
        return MISSING, f"the {noun} goes around something else", True
    return THERE, ""


def shapes_of(words):
    return [shape for shape in (*KNOWN.values(), *(recipes.SHAPES[name] for name in ANYWHERE)) if (hit := [*shape.words.finditer(words.lower())]) and hit[-1].end() == len(words)]


def named(shape, files, areas):
    return [one for area in areas for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if shape.words.search(creatures.called(one).lower())]
