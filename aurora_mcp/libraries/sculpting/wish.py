"""The user's own words become the steps: "a black marble throne with gold trim and a skull on each armrest". A small model that writes the steps itself copies the examples of the tool and builds anew what the original has.
The original of the game stays whole; only what the wish says is changed on it, and what has no place there or no likeness in the game is left out and named. Nothing comes on that has no word in the wish."""
import math
import re
from typing import NamedTuple

import begun
import furniture
import modelbook
import paintbox
import steps as words
from shelf import bench

LINKS = ((r"without|missing|lacking|(?:that|which|who)(?: has| have)? (?:lost|misses|lacks|is missing)", "lost"), (r"(?:tied|bound|wrapped|held together) (?:up )?(?:with|by|in)", "tied"), (r"holding|carrying|bearing|wielding|(?:that|which|who) (?:holds?|carr(?:y|ies)|bears?|wields?|lifts?)", "holds"), (r"(?:standing |sitting |lying )?on(?= an? )", "upon"), (r"(?:from|on|in) (?:which|whose [a-z]+)|from whose [a-z]+", "hangs"),
         (r"covered (?:in|with|by)|overgrown with|with|having|(?:that|which|who) (?:has|have|is|are|wears?|stands?)", "with"))  # what joins a part of the wish to the thing
LINK = rf"\s*,?\s*(?<![a-z])(?:{'|'.join(f'(?P<{name}>{pattern})' for pattern, name in LINKS)})(?![a-z])\s*|\s*:\s*"
PLACE = r"\b(?:beside\b.*|next to\b.*|on (?:each|both|the|its|his|her|top|it|them)\b.*|on$|in (?:each|both|the|its|his|her|it|them|a circle)\b.*|(?:around|behind|under|above|over|inside|across|at|from|in front of)\b.*)$"
SIZES = {"tiny": 0.5, "small": 0.7, "little": 0.7, "low": 0.8, "tall": 1.25, "high": 1.25, "big": 1.3, "large": 1.3, "great": 1.3, "huge": 1.6, "giant": 1.6, "massive": 1.4}  # against the original
PLAINLY = set("old ancient new simple plain ornate fine rich poor broken ruined wrecked damaged round circular twisted leaning crooked tilted lopsided tapering tapered bent cracked crumbling shattered weathered worn dark light heavy".split())
IN_HAND = r"\b(?:sword|spear|axe|mace|hammer|staff|bow|halberd|scythe|dagger|torch|shield|cup|goblet|skull|book|lantern|trident|club|flail|wand|scimitar|sickle)s?\b"
HAS_TOP = r"\b(?:altar|shrine|pedestal|plinth|table|desk|chest|crate|box|barrel|wagon|cart|carriage|pillar|column|obelisk|shelf|bookshelf|bookcase|anvil|sarcophagus|coffin|tomb|bench|stool|stump|keg|counter|bar|mantelpiece|fireplace)(?:s|es)?\b"  # where something without a place stands
SHELTERS = r"\b(?:well|altar|shrine|stall|grave|tomb|fountain|statue|table)s?\b"  # over what a roof on posts belongs
WEAPONS_OF_A_FIGURE = "blade", "handle", "sword", "shield", "spear"


class Plan(NamedTuple):
    title: str
    steps: list
    left: list     # [(what of the wish is left out, why)]
    asked: str     # the wish itself, in small letters
    fresh: bool = False  # the game has nothing like it, and it is built from plain shapes


ROUND = r"\b(?:pillar|column|post|vase|urn|pot|obelisk|pedestal|cannon|log)s?$"  # around what bands go
OVENS = r"\b(?:oven|forge|furnace|fireplace|stove|hearth|kiln)s?\b"
FLAT = r"\b(?:door|gate|window|banner|flag|sign|shield|tapestry|painting|carpet|rug)s?\b"  # what is put on such a thing without a place is on its front
PLACES = r"\b(?:tower|inn|shop|store|storeroom|forest|wood|jungle|swamp|desert|oasis|beach|coast|harbou?r|port|dock|island|mountain|valley|field|meadow|clearing|garden|park|orchard|farm|barn|stable|mill|mine|quarry|cave|cavern|lair|den|dungeon|crypt|catacomb"          r"|cemetery|graveyard|battlefield|camp|outpost|fort|fortress|keep|castle|palace|manor|house|hut|cottage|home|village|town|city|street|alley|square|plaza|market|courtyard|yard|library|study|school|academy|laborator(?:y|ium)|workshop|smithy|bakery|brewery"          r"|kitchen|cellar|attic|bedroom|bedchamber|bathroom|chamber|room|hall|corridor|vault|treasury|prison|jail|cell|arena|tavern|pub|temple|church|chapel|cathedral|tomb|mausoleum|monastery|abbey|sanctuary|ruin|sewer|bridge|road|crossroads|area|place)s?$"
CLIMBS = {"ivy", "vine", "creeper", "root", "web", "cobweb", "spiderweb", "slime", "smoke", "steam", "water"}  # no thing with a place, but what grows, burns or runs over all of it
CLOTH = {"cloth", "blanket", "curtain", "sheet", "sail", "canvas", "upholstery", "cover"}
SEEN_INTO = r"\b(?:cage|gibbet)s?\b"
VERB = r" (?:glow|hang|shin|burn|dangl|sit|stand|li|rest|perch|sleep)(?:e?s|t?ing|ying)?$"


def plain(text):
    text = re.sub(r"\bgolden\b", "gold", re.sub(r"\bsilvern?\b", "silver", str(text), flags=re.I), flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"^\W*(?:(?:make|sculpt|build|model|create|give) (?:me )?)?(?:(?:an?|the|my|one) )?", "", str(text).lower().replace("_", " "))).strip(" .!")


def place_of(name):
    """The place that a wish names for its thing: of "a tavern with a wine rack" the Tavern, or "" """
    text, thing = plain(name), plain(thing_of(name))
    before = re.sub(r"\s*(?:,|\bwith|\bthat has|\bin which|:)?\s*(?:an?|the)?\s*$", "", text[:-len(thing)] if thing != text and text.endswith(thing) else "")
    return " ".join(w if w in ("of", "the", "a", "an") else w.capitalize() for w in re.split(r" with (?:an? |the )?", before)[-1].split()) if 2 < len(before) else ""


def a_place(head, rest):
    """Whether the first word of "a barracks with a narrow bed" is where the thing stands. An office, a salon and a lab are no things of the game, and nobody can list all such words: what the game has nothing like is a place if one real thing is in it"""
    first = parted(rest)[0]
    if re.search(PLACE, first) and not re.search(r"\bin (?:it|them)$", first):  # "a tomb with a cross on the lid" has a lid
        return False
    if re.search(PLACES, head):
        return True
    if " of " in head and begun.made_new(title_of(head))[0]:  # a bust of a king
        return False
    noun = head.split()[-1]
    return bool(not begun.nearest(title_of(head)) and not begun.made_new(title_of(head))[0] and not begun.palette_has(noun))


def thing_of(name):
    """The thing alone, of "a chapel with a white marble altar with a gold cup on top": a small model hands over the place, too, and a chapel is an area"""
    text = plain(name)
    head, more = parted(text)
    rest = re.search(LINK, text)
    if not more or not rest or more[0][0] not in ("with", "hangs") or not re.match(r"an? |the |some |two |three |four ", text[rest.end():]):
        return name
    rest = text[rest.end():]
    if not a_place(head, plain(rest)):
        return name
    inner = thing_of(rest)
    real = lambda title: any(getattr(like, "kind", "placeable") != "item" for like in begun.nearest(title)) or bool(begun.made_new(title)[0])
    return inner if inner != rest or real(title_of(rest)) else name


def is_wish(name):
    """Whether a name says more than how the thing is called"""
    return bool(re.search(LINK, plain(name)) or " of " in plain(name) and paintbox.materials_in(plain(name).split(" of ", 1)[1]) or two_colors(plain(name)))


def two_colors(text):
    """("red", "white", the rest of it) of "red and white tent", or None"""
    m = re.match(r"(.*?)\b([a-z]+)(?: and |-and-|/)([a-z]+) (.+)", text)
    return (m[2], m[3], f"{m[1]}{m[4]}") if m and paintbox.only_color(m[2]) == m[2] and paintbox.only_color(m[3]) == m[3] else None


def parted(text):
    """-> (what it is, [(verb, one thing of it)])"""
    spans = [*re.finditer(LINK, text)]
    if spans and ":" in spans[0][0]:  # "a war machine: a wagon with ..." is that wagon
        return parted(plain(text[spans[0].end():]))
    if not spans:
        return text, []
    thing, comma, how = text[:spans[0].start()].strip().partition(", ")  # "a lamp post of black iron, bent at the top"
    thing = f"{re.sub(r' (?:at|in|on) .*', '', how)} {thing}" if comma and how.split()[0] in PLAINLY else thing + comma + how
    out = []
    for m, end in zip(spans, [*(n.start() for n in spans[1:]), len(text)]):
        verb, some = m.lastgroup or "with", []
        for one in re.split(r"\s*,\s*(?:and )?|\s+and\s+", text[m.end():end]):
            if some and paintbox.only_color(some[-1].split()[-1]) == some[-1].split()[-1]:  # "red and white stripes" are one thing
                some[-1] += f" and {one}"
            elif one.strip():
                some.append(one.strip())
        out += [(verb, one) for one in some]
    return thing, out


def title_of(name):
    """How the thing is called: "tall bookshelf of dark walnut with brass corners" is a Tall Dark Walnut Bookshelf"""
    first, colon, rest = plain(name).partition(": ")
    head = parted(plain(name))[0]
    if colon and rest and not re.search(LINK, first):  # "a war machine: a wagon with ..." is a War Machine Wagon
        head = f"{first} {head}"
    if two := two_colors(head):
        head = f"{two[0]}-{two[1]} {two[2]}"
    before, of, stuff = head.partition(" of ")
    if of and (found := paintbox.materials_in(stuff)) and not re.sub(r"\b(?:an?|the|some)\b", "", stuff.replace(found[0][2], "")).strip():
        for *_, less in paintbox.materials_in(before)[:len(before.split()) - 1]:  # "a wooden bench of dark oak" is of dark oak
            before = re.sub(rf"\b{re.escape(less)}\b ?", "", before).strip() or before
        first = re.match(rf"((?:(?:{'|'.join([*SIZES, *PLAINLY])}) )*)(.+)", before)
        head = f"{first[1]}{found[0][2]} {first[2]}"
    return " ".join(w if w in ("of", "a", "an", "the") else w.title() if "-" in w else w.capitalize() for w in head.split())


def many_in(text):
    m = re.match(rf"(?:({'|'.join(sorted(words.MANY, key=len, reverse=True))}|\d+|an?|the|its|his|her) )?(.+)", text)
    said = m[1] or ""
    return (int(said) if said.isdigit() else words.MANY.get(said, 1)), m[2]


def read(name, like=None):
    """The wish as steps on the nearest thing of the game"""
    asked, title = plain(name), title_of(name)
    head, more = parted(asked)
    likes, haks = like and [like] or begun.nearest(title, [f"remove the {said}" for verb, said in more if verb == "lost"]), tuple(bench.module_haks())
    fresh, put = ([], "") if like else begun.made_new(title, asked)
    if fresh and (begun.recipe_of(title, asked) or not likes):  # the game has nothing like it
        likes = []
    else:
        fresh, put = [], ""
    row = modelbook.whole(likes[0].models, haks) if likes else None
    own = [piece[0] for piece in row["pieces"]] if row else []
    noun = modelbook.head_of(title).split()[-1] if modelbook.head_of(title) else ""
    figure = bool(begun.figure_in(title) or re.search(begun.STATUE, head))
    out, left, hands = [], [], ["right", "left"]
    if two := two_colors(head):
        stuff = "cloth" if re.search(r"\b(?:tent|banner|flag|curtain|carpet|rug|pavilion|awning|stall)s?\b", head) else "wood" if not re.search(begun.OF_STONE, head) else "stone"
        out.append(f"paint everything {two[0]} {stuff} with {two[1]} stripes")
    if row and re.search(r"\blong\b", head):
        i = 0 if row["size"][0] > 0.8 * row["size"][1] else 1
        out.append(f"make everything {1.3 * row['size'][i]:.2f} m {('wide', 'deep')[i]}")
    if row and (m := re.search(r"\b(narrow|slim|wide|broad)\b", head)):
        i = 0 if row["size"][0] < 0.8 * row["size"][1] or m[1] in ("wide", "broad") else 1 if row["size"][1] < 0.8 * row["size"][0] else 0
        out.append(f"make everything {(0.78 if m[1] in ('narrow', 'slim') else 1.3) * row['size'][i]:.2f} m {('wide', 'deep')[i]}")
    for word, much in SIZES.items() if row else ():
        if re.search(rf"\b{word}\b", head):
            size = max(row["size"]) if much < 1 or word not in ("tall", "high") else row["size"][2]
            if much < 1 and size > 1.0 or much > 1 and (word not in ("tall", "high") or size < 2.3):  # what is taller than a door is tall
                out.append(f"make everything {much} times larger")
            break
    for verb, said in more:
        many, what = many_in(said)
        place = (m := re.search(PLACE, what)) and m[0] or ""
        thing = what[:m.start()].strip() if m else what
        if m and not thing:
            thing, place = what, ""
        if fresh and not re.sub(r"^in (?:it|them)$", "", place) and put and not re.search(r"^(?:rope|corner|band|strap|crack|moss|trim)", thing.split()[-1]):
            place = put
        if begun.HAS.get(likes[0].code if likes else "", {}).get(furniture.one_of(thing.split()[-1])) in ((many, 2) if many == 1 else (many,)) and not place:  # one sees them on it
            continue
        steps, why = part_of(verb, what, thing, place, many, noun, head, own, figure, hands, bool(row) and row["size"][2] > 1.3 * max(row["size"][:2]), lambda: footing(likes[0].models, haks) if row else 0.0)
        out += steps
        left += [(said, why)] if why else []
    many = [n for n, step in enumerate(out) if re.fullmatch(r"add ([2-9]|\d\d+) .+ on top of everything", step)]
    single = [n for n, step in enumerate(out) if re.fullmatch(r"add a .+ on top of everything", step)]
    if row and len(single) + len(many) > 1 and (n := next((n for n in single if re.search(r"\b(?:cushion|pillow)\b", out[n])), None)) is not None:  # the others stand beside it, and not on it
        out[n] += f", {0.5 * row['size'][0]:.2f} m wide, {0.8 * row['size'][1]:.2f} m deep, 0.12 m high"
        single, many = [k for k in single if k != n], []
        out[:] = [f"{step}, {0.36 * row['size'][0]:.2f} m to the left" if k in single else step for k, step in enumerate(out)]
        single = []
    if len(single) > 1 and row and not any(re.fullmatch(r"add \d+ .+ on top of everything", step) for step in out):  # a candle and a book on one table don't stand in one another
        for k, n in enumerate(single):
            far = (2 * k / (len(single) - 1) - 1) * 0.27 * row["size"][0]
            out[n] += f", {abs(far):.2f} m to the {'left' if far < 0 else 'right'}" if abs(far) > 0.02 else ""
    elif single and many and row:
        for n in (*single, *many):
            out[n] += f", {0.2 * row['size'][1]:.2f} m to the {'front' if n in single else 'back'}"
    if likes and (hold := begun.FIGURES.get(likes[0].code)) and (n := next((n for n, step in enumerate(out) if re.fullmatch(r"add an? .+ in the (?:left|right) hand.*", step)), None)) is not None:
        much = next((float(m[1]) for step in out if (m := re.fullmatch(r"make everything ([\d.]+) times larger", step))), 1.0)
        spot = ", ".join(f"{v * much:.2f}" for v in hold[1])
        out[n] = re.sub(r" in the (?:left|right) hand", f" standing at {spot}", out[n])
        out[n:n] = [f"remove the {piece}" for piece in hold[0] if piece in own]
    return Plan(title, [*fresh, *out], left, asked, bool(fresh))


def footing(models, haks):
    """How wide it has to be under this thing: as far as its feet reach, and for what spreads its wings at least two fifths of them"""
    spots = [p for part in modelbook.parts(models, haks) for p in part.spots]
    if not spots:
        return 0.0
    low, high = [min(p[i] for p in spots) for i in range(3)], [max(p[i] for p in spots) for i in range(3)]
    feet = [p for p in spots if p[2] < low[2] + 0.05 * (high[2] - low[2])]
    return max(max(max(p[i] for p in feet) - min(p[i] for p in feet), 0.4 * (high[i] - low[i])) for i in (0, 1))


def part_of(verb, what, thing, place, many, noun, head, own, figure, hands, slim=False, wide=lambda: 0.0):
    """One part of the wish -> ([steps], why it is left out or "")"""
    last = furniture.one_of(thing.split()[-1])
    stuff = next((name for *_, name in paintbox.materials_in(thing) if furniture.one_of(name) != last), "") or paintbox.only_color(thing) or ""
    of = f", {stuff}" if stuff else ""
    count = f"{many} " if many > 1 else "a "
    if verb == "upon" and last in ("stump", "log", "pedestal", "plinth") and known(thing) and (much := wide()):
        return [f"add a {thing} under everything, {1.15 * much:.2f} m wide"], ""
    if verb == "upon":
        return [], f"that is a second thing under it. Make the {noun} alone, and then place it there"
    has = next((piece for piece in own if furniture.one_of(re.sub(r"\d+$", "", piece)) == last), "")
    if verb == "lost":
        if last == "wheel":
            return ["take off the left wheel"], ""
        gone = [piece for piece in own if last in piece.split() or last == "arm" and re.fullmatch(r"left (?:upper arm|forearm|hand)", piece)]
        return ([f"remove the {piece}" for piece in gone], "") if gone else ([], f"the original has no {last} of its own that could go")
    if grown := next((word for word in words.GROWN if word == last), None):
        return [f"add {grown} to everything"], ""
    if last == "crack":
        return [f"add {many if many > 1 else 3} cracks to everything"], ""
    if last in ("trim", "band", "strap", "lock", "fitting", "ornament", "decoration") and stuff:
        if last in ("band", "strap") and re.search(r"\b(?:barrel|keg|cask|tub|bucket)s?$", noun):
            return [], "the original has its own already, painted on its wood"
        if last in ("band", "strap") and re.search(ROUND, noun) and not has:
            return [f"put {stuff} bands around everything"], ""
        if last == "trim" and not has and re.search(r"\b(?:coffin|sarcophagus|tomb|altar|pillar|column|pedestal|plinth|obelisk|vase|urn|pot|fountain|well|birdbath)(?:s|es)?$", noun):  # stone has none that could be painted
            return [f"put {stuff} bands around everything"], ""
        return [f"paint the {'trim' if last in ('ornament', 'decoration') else last + 's' * (last in ('band', 'strap', 'fitting'))} {stuff}"], ""
    if verb == "tied" or last == "rope" and "around" in place:
        return [f"put {stuff or ('straw' if last == 'rope' else 'leather')} bands around everything"], ""
    if last == "stripe":
        return [], "stripes go onto a thing of two colors: \"a red and white ...\""
    if m := re.match(r"(.+?) (?:that|which|who) (hangs?|dangles?|sits?|stands?|lies?|rests?|perch(?:es)?|sleeps?)$", thing):  # "a lantern that hangs from it"
        return part_of("hangs" if m[2][0] in "hd" else "with", what, m[1], place, many, noun, head, own, figure, hands, slim)
    if verb == "hangs" and re.search(r" (?:sit|stand|li|rest|perch|sleep)(?:e?s|t?ing|ying)?$", thing):  # "in which a stone lion sits"
        return part_of("with", what, re.sub(VERB, "", thing), "on top", many, noun, head, own, figure, hands, slim)
    if verb == "hangs":
        thing = re.sub(VERB, "", thing)
        last = furniture.one_of(thing.split()[-1])
        color = paintbox.only_color(thing)
        light = f", glowing {color + ' ' if color else ''}light" if re.search(r"\b(?:glow|shin|burn)", f"{what} {thing}") and "glowing" not in thing else ""
        return ([f"add a {thing} hanging from the tip of everything{light}"], "") if known(thing) else ([], "neither the game nor this tool has such a thing")
    if last in ("opening", "hole", "doorway") and (re.search(OVENS, noun) or place):
        return [f"cut a {thing} {place if re.search(rf'{words.SIDE}', place) else 'into the front of everything'}"], ""
    if last == "chimney" and re.search(OVENS, noun):
        if (has or slim) and stuff:  # it is a part of the oven
            return [f"paint the {has} {stuff}"] if has and has != "body" else [f"split the top 45% of {'the body' if 'body' in own else 'everything'} called chimney", f"paint the chimney {stuff}"], ""
        return ([], "the original has its own already") if has or slim else ([f"add a chimney on top of everything{of}"], "")
    if last == "leg" and not has and stuff and re.search(r"\b(?:arm ?chair|chair|throne|chest|couch|sofa|stool|bench|cabinet)s?$", noun):
        return [f"add four legs under the corners of everything, 0.09 x 0.09 x 0.14 m{of}"], ""
    if last == "corner":
        return [f"add fittings in the corners of everything{of or ', brass'}"], ""
    if re.search(r"\barm ?rests?\b", place):
        return [f"add a {thing} on each armrest"], ""
    if last == "roof":
        if re.search(r"\b(?:domed?|round|vaulted|onion)\b", thing) or not re.search(SHELTERS, noun):
            return [], "the game has nothing like it, and the original keeps its own"
        return [f"add a canopy called roof over everything{of or ', old oak'}"], ""
    if last == "bucket" and "well" in noun:
        return [f"add a bucket over the middle of the body{of or ', old oak'}"], ""
    if has and many > 1:
        return [f"change the number of the {has} to {many}", *([f"paint the {has} {stuff or 'wax'}"] if last == "candle" or stuff else [])], ""
    if has and not place:
        return ([f"paint the {has} {stuff}"] if stuff else []), ""
    if last == "plate" and not place:
        return [f"put {stuff or 'iron'} plates on both sides of the body"], ""
    if figure and (verb == "holds" or "hand" in place) and re.search(IN_HAND, thing):
        side = (re.search(r"\b(left|right)\b", place) or [""])[0] or ("left" if last == "shield" and "left" in hands else hands[0] if hands else "")
        if side not in hands:
            return [], "both hands hold something already"
        gone = [f"remove the {piece}" for piece in own if piece in WEAPONS_OF_A_FIGURE] if len(hands) == 2 else []
        hands.remove(side)
        own_stuff = next((name for *_, name in paintbox.materials_in(head)), "") if re.search(begun.STATUE, head) and not stuff else ""  # a statue holds what is cast with it
        return [*gone, f"add a {thing} in the {side} hand{f', {own_stuff}' if own_stuff else ''}"], ""
    if figure and last in ("crown", "helmet", "hat") and not place:
        place = "on top"
    if last in CLOTH and stuff and not has:
        return [f"paint the cloth {stuff}"], ""
    if last in ("flame", "fire") and re.search(r"\b(?:brazier|torch|fireplace|forge|lamp|altar|bowl|candle|pit|campfire)s?\b", noun) and not re.search(r"on top|rim|edge", place):
        place = "on top"
    if last in CLIMBS:
        return [], "it grows, burns or runs over a thing, and has no place that could be measured. As a thing of the game it can be placed there"
    if not known(thing):
        if not known(f"{last} statue"):  # a dragon on a fountain is one of stone
            return [], "neither the game nor this tool has such a thing"
        thing = re.sub(r"\w+$", f"{last} statue called {last}", thing)
        thing = thing if stuff else f"{next((name for *_, name in paintbox.materials_in(head)), 'grey stone')} {thing}"  # the dragon on a fountain is no black one
    if last == "cross" and "on" in (place or "on"):  # flat it is two bars across a lid
        thing = re.sub(r"\bcross(?=(?:es)?$)", "standing cross", thing)
    big = next((much for word, much in SIZES.items() if re.match(rf"{word}\b", thing)), None)
    larger = [f"make the {thing.split()[-1]} {big} times larger"] if big and many == 1 else []
    put = f"add {count}{thing}"
    if "rack" in noun and not place:
        return [*(["take off the weapons"] if re.search(IN_HAND, thing) else []), f"{put} on the front of everything"], ""
    if place == "inside" and re.search(SEEN_INTO, noun):
        return [f"{put} inside everything"], ""
    flat = words.form_in(words.Text(f"add {thing}", []))[0]
    if not place and flat and flat.flat and re.search(FLAT, noun):
        return [f"{put} on the front of everything"], ""
    if re.match(r"beside|next to", place):
        return [], "what stands beside it is a thing of its own: place it there"
    if re.match(r"(?:in|on|over) the (?:middle|center|centre|lid|cover|top|slab)$", place) and re.search(HAS_TOP, noun) and not (place.endswith("lid") and "lid" in own):
        place = "on top"
    if re.match(r"(?:on|at|over) the (?:rim|edge|brim|lip)$", place):
        return [f"{put} on the rim of everything", *larger], ""
    if re.match(r"on the \w+ board$", place):
        return [f"{put} on top of {place[3:]}"], ""
    if re.match(r"on top\b|on$|on (?:it|them)$|above\b|over\b", place) or not place and re.search(HAS_TOP, noun):
        return [f"{put} on top of everything", *larger], ""
    if re.match(r"(?:around|behind|in front of)\b", place) or re.search(rf"\b{words.SIDE}", place) or any(re.search(rf"\b{re.escape(piece)}\b", place) for piece in own):
        return [f"{put} {re.sub(r'(?:his|her|its|each|both)(?= )', 'the', place)}", *larger], ""
    return [], f"the {noun} has no place for it that could be measured. Say where: \"on top\", \"on the front\", \"in the right hand\""


def known(thing):
    text = words.Text(f"add {thing}", [])
    if words.form_in(text)[0]:
        return True
    form, said = words.thing_in(text)
    if form and (begun.PLAIN.get(said) or begun.PLAIN.get(words.singular(said.split()[-1]))):  # a cup is the goblet of the game
        return True
    like = form and begun.like_of(form.options["thing"])
    noun = furniture.one_of(said.split()[-1]) if form else ""
    said_so = [furniture.one_of(w) for w in re.findall(r"[a-z]+", re.split(r" - |, | \(| of ", like.name.lower())[0])] if like else []
    if noun == "statue":
        return bool(like and " " in thing and thing.split()[-2] in like.name.lower())
    return bool(form and (not like or like.kind == "model" or said_so and (said_so[-1].endswith(noun) or said_so[0] == noun)))  # a "Bulwark of the Great Dragon" is no dragon


def noun_of(said):
    """What a part of the wish is: of "a lantern that hangs from it" the lantern"""
    what = re.sub(PLACE, "", many_in(said)[1]).strip() or said
    what = re.sub(r" (?:that|which|who) \w+$", "", what)
    return furniture.one_of(re.sub(VERB, "", what).split()[-1])


def strange(asked, todo):
    """[names] of new pieces for which the wish has no word: a ring on the head of a statue, a lattice behind a bookshelf"""
    said = {furniture.one_of(w) for w in re.findall(r"[a-z]+", asked.lower())}
    return [step["name"] for step in todo if step["do"] == "add" and not {furniture.one_of(w) for w in re.findall(r"[a-z]+", step["name"])} & said and not (step["name"] == "body" and not step.get("to")) and not begun.of_a_recipe(step["name"])]


def missing(asked, todo, own=(), left=()):
    """[parts of the wish] that nobody made and nobody named as left out"""
    out, made = [], " ".join(str(step.get(key, "")) for step in todo for key in ("do", "name", "piece", "look", "what", "over")).lower()
    made = {furniture.one_of(w) for w in re.findall(r"[a-z]+", f"{made} {' '.join(own)}".lower())}
    for verb, said in parted(plain(asked))[1]:
        last = noun_of(said)
        names = {last, *{"corner": ("fitting",), "trim": ("band", "only", "corner", "fitting"), "crack": ("crack",), "strap": ("band",), "rope": ("band",), "chain": ("band",), **dict.fromkeys(("opening", "hole", "doorway"), ("cut",)), **{word: ("cloth", "only") for word in CLOTH}, "moss": ("mossy",)}.get(last, ())}
        if verb == "lost":
            fine = any(step["do"] == "lose" or step["do"] == "remove" and last in str(step.get("piece")) for step in todo)
        else:
            fine = bool(names & made) or last in ("trim", "band", "lock", "fitting", *CLOTH) and any(step.get("only") for step in todo)
        if not fine and said not in left:
            out.append(said)
    return out


def points(asked, todo, own=(), left=(), such=True):
    """[(a thing that the wish says, whether it is there)]: what it is, and of each part itself, its number, what it is of and where it sits. The wish is what counts: what the tool itself left out is a point that is lost, and what
    the original has beside it gives none"""
    head, more = parted(plain(asked))
    lost = {*left, *missing(asked, todo, own, left)}
    looks = " ".join(str(step.get("look") or "") for step in todo).lower()
    said = lambda text: [name for *_, name in paintbox.materials_in(text)] or [word for word in [paintbox.only_color(text)] if word]
    seen = lambda name, where: all(word in where or furniture.one_of(word) in where for word in name.lower().split())
    out = [(title_of(asked), such)] + [(f"{name}", seen(name, looks) or bool(re.search(r"\bwood", name)) and "wood" in own) for name in said(head)]
    out += [(word, any(step["do"] in ("size", "turn", "twist", "bend", "circle", "crack", "rough", "taper") for step in todo) or word in ("tall", "high", "long", "round") and such) for word in head.split() if word in SIZES or any(re.fullmatch(pattern, word) for pattern, *_ in begun.SHAPES)]
    for verb, one in more:
        many, what = many_in(one)
        there = one not in lost
        place, thing = re.search(PLACE, what), re.sub(PLACE, "", what).strip()
        new = [step for step in todo if step.get("name") and furniture.one_of(re.sub(r"\d+$", "", step["name"]).split()[-1]) == noun_of(one)]
        out.append((thing or what, there))
        if many > 1:
            out.append((f"{many} of them", there and (not new or len(new) == many or any(step.get("many") == many or step.get("rel") in ("corners", "ledges") for step in new))))
        out += [(f"{thing}: {name}", there and (seen(name, looks) or bool(new) and not any(step.get("look") for step in new) and re.fullmatch(r"wood(?:en)?|stone|glass", name) is not None)) for name in said(thing)]
        if place:
            out.append((f"{thing}: {place[0]}", there and (not new or any(step.get("rel") or step.get("at") for step in new))))
    return out


def unfit(asked, todo, own=(), left=()):
    """What a strict eye finds in the steps of a sculpture beside the words of the wish: [sentences]. What floats or is stuck inside of the rest is seen in Blender, and not here"""
    out = [f"the {name} has no word in the wish" for name in strange(asked, todo)] + [f"{what!r} is neither made nor named as left out" for what in missing(asked, todo, own, left)]
    much = math.prod(step.get("share") or 1.0 for step in todo if step["do"] == "size" and step.get("piece") == "all")
    if not 0.55 < much < 1.8 and not re.search(rf"\b(?:{'|'.join(SIZES)})\b|\d", asked.lower()):
        out.append(f"it is {much:.2f} times as large as in the game, and nobody asked for that")
    return out
