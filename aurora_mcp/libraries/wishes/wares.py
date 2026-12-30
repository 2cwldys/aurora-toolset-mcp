"""Whoever sells something in a wish: a stall with the goods on it, somebody behind it who praises them, a shop that opens, and the talk that opens it. Eight stalls with eight goods, or one merchant who sells
fish. For demands.PLACED and demands.CHECKS. The shops are the game's own ones that come nearest to the goods; what is in them the user changes in the toolset."""
import json
import re

import demands
import maker
import naming
import telling
from creatures import called
from demands import MISSING, THERE, Demand

# words for the goods: (how the stall is called, who sells them, how that one looks, the thing of the palette that lies there, the game's shop, what they call out)
GOODS = (
    ("fish|herrings?|eels?|crabs?", "Fish", "Fishmonger", "a man in an apron", "tm_pl_rackfish01", "nw_storebar01", "Fresh fish, caught this morning! Smell it, it smells of nothing but the sea."),
    ("bread|cakes?|pies?|pastr(?:y|ies)", "Bread", "Baker", "a man in an apron", "x0_bread", "nw_storebar01", "Bread, still warm! There is no better loaf in the whole town."),
    ("cloth|silks?|fabrics?|clothes|wool|linen", "Cloth", "Tailor", "a woman in a green dress", "plc_bltofcloth", "x2_merc_dye", "Feel this cloth! Finer than anything the nobles wear, and half the price."),
    ("weapons?|swords?|blades?|knives|axes", "Weapon", "Weapon Merchant", "a man in leather armor", "plc_weaponrack", "nw_storeweap001", "Good steel, and sharp! One of these saved my own life, believe me."),
    ("armou?rs?|shields?|helmets?", "Armor", "Armor Merchant", "a man in leather armor", "x0_tres_noammed", "nw_storeweap002", "Armor that holds! Hit it as hard as you like, it won't even show."),
    ("potions?|elixirs?|herbs?|remed(?:y|ies)", "Potion", "Alchemist", "an old man in a blue robe", "tm_pl_btlblue", "nw_storemagic001", "Potions for every need! My own recipes, and nobody ever came back to complain."),
    ("fruits?|apples?|vegetables?|berr(?:y|ies)", "Fruit", "Fruit Seller", "a woman in a brown dress", "tm_pl_frutapple1", "nw_storebar01", "Sweet apples, ripe berries! Try one, and you will want the whole basket."),
    ("jewel(?:ry|lery|s)?|rings?|gems?|amulets?", "Jewelry", "Jeweler", "a man in a purple outfit", "ir_gem3", "nw_storespec001", "Rings and stones that shine like stars! This one was made for you."),
    ("pottery|pots?|vases?|jugs?|bowls?", "Pottery", "Potter", "a man in brown clothes", "tm_pl_potclaymed", "nw_storgenral001", "Pots and jugs, thrown by my own hands! They keep water cool on the hottest day."),
    ("books?|scrolls?|maps?", "Book", "Book Seller", "an old man in a gray robe", "plc_bookpiles", "nw_storemagic002", "Books and scrolls! There is more in one of these than in most heads around here."),
    ("meats?|sausages?|hams?", "Meat", "Butcher", "a man in an apron", "tm_pl_rackfish01", "nw_storebar01", "The best meat for miles! Your dog will love you, and your guests even more."),
    ("wines?|beers?|ales?|mead", "Wine", "Wine Seller", "a fat man in a red outfit", "tm_pl_btlgreen", "nw_storebar01", "Wine from the southern hills! One cup, and the world is a better place."))
ANY = ("", "Market", "Merchant", "a man in a brown outfit", "", "nw_storgenral001", "Look at my goods! You will find nothing better today.")
NAMES = "|".join(row[0] for row in GOODS)
STALLS = re.compile(rf"(?P<many>{demands.NUMBER.pattern})\s+(?:[\w-]+\s+)?(?P<stalls>(?:market )?(?:stalls?|(?<!s )stands|booths))\b(?P<rest>[^.;!?\n]*)", re.I)
SOMEBODY = re.compile(r"\b(?:somebody|someone|an?\s+(?:seller|merchant|trader|vendor))\s+(?:stands?|sits?|waits?|is)\s+(?:behind|at)\s+(?:each|every|both|all)\b[^.;!?\n]*|\beach\s+(?:one\s+)?(?:of them\s+)?(?:with|has)\s+(?:somebody|someone|an?\s+(?:seller|merchant|trader|vendor))\b[^.;!?\n]*", re.I)
SELLS = re.compile(rf"\bsells?\s+(?:(?:his|her|their|some|the|fresh)\s+)*(?P<what>[\w'-]+)(?:\s+(?:at|from|behind)\s+(?P<stall>(?:an?|the|his|her|another|the\s+(?:other|next))\s+(?:[\w-]+\s+)?(?:stall|stand|booth|counter|table)))?", re.I)
A_STALL = r"(?:market )?(?:stalls?|(?<!s )stands?|booths?)"
# "A stall sells honey and candles, another one sells wooden toys": the stall says what lies there, and somebody has to be behind it
STALL_SELLS = re.compile(rf"\b(?P<who>(?:an?|the|one|each|every|{demands.NUMBER.pattern})\s+(?:[\w-]+\s+)??{A_STALL}|(?:the\s+)?(?:another|other|first|second|third|fourth|next|last)(?:\s+(?:one|{A_STALL}))?|one)\s+(?:of\s+(?:them|the\s+stalls)\s+)?"
                         rf"(?:(?:that|which)\s+)?(?:sells?|offers?)\s+(?P<goods>[^.;:!?\n]+?)(?=\s*(?:[.;:!?\n]|$)|\s*,?\s*\b(?:and\s+)?(?:another|one|the\s+(?:other|second|third|fourth|next|last)|each|both|all|with|where|while|behind)\b)", re.I)
LOOKS = "a woman in a brown dress", "a man in a green outfit", "an old woman in a gray dress", "a young man in a blue outfit"  # of those who sell what GOODS doesn't know, one after the other
LAID = re.compile(r'place\(area="AREA", things=\[\{"kind": "placeable", "what": "(?P<code>\w+)"')
MIDDLE = re.compile(r"\b(?:fountain|well)\b", re.I)
SCRIPT = "open_shop"
CODE = 'void main()\n{\n    // Opens the shop that stands nearest to whoever is spoken to\n    object oShop = GetNearestObject(OBJECT_TYPE_STORE);\n    if (GetIsObjectValid(oShop)) OpenStore(oShop, GetPCSpeaker());\n}\n'


def goods_in(text):
    """The rows of GOODS that a text names, each once, in its order"""
    out = []
    for hit in re.finditer(rf"\b(?:{NAMES})\b", text, re.I):
        row = next(one for one in GOODS if re.fullmatch(one[0], hit[0], re.I))
        if row not in [one for _, one in out]:
            out.append((hit, row))
    return out


def row_of(goods, n=0):
    """The row for what one stall sells, by the first thing that is said: "honey and candles" -> the Honey Stall and the Honey Seller"""
    first = re.split(r"\s*(?:,|\band\b|\bor\b)\s*", goods.strip(), maxsplit=1)[0]
    if known := goods_in(first):
        return known[0][1]
    noun = naming.singular(first.split()[-1]).capitalize()
    return "", noun, f"{noun} Seller", LOOKS[n % len(LOOKS)], "", ANY[5], ANY[6]


def of_animals(wish, hit):
    """A stall in a stable, at which nothing is sold"""
    return bool(re.search(r"\b(?:horses?|stables?)\b", wish[max(0, hit.start() - 40):hit.end()], re.I))


def behind_stalls(wish, some, middle):
    """[Demand] with the stalls of a wish that say themselves what they sell: each has its name, somebody behind it and a shop with just these goods"""
    first = re.search(rf"\b{A_STALL}\b", wish, re.I)
    hits = [hit for hit in STALL_SELLS.finditer(wish) if first.start() < hit.end("who")]
    lies = lambda one, start, end: one.start < end and start < one.start + len(one.words)
    place = next((one.place for one in some if lies(one, hits[0].start(), hits[-1].end())), "")
    known, of_each = [], []
    for hit in hits:  # "two stalls sell fruit and flowers" are a Fruit Stall and a Flower Stall, and one gets both at each of them
        parts = re.split(r"\s*(?:,\s*(?:and\s+)?|\band\b)\s*", hit["goods"].strip())
        many = min(demands.number(re.split(r"\s+", hit["who"].strip())[0], "x"), 8) if re.search(r"s$", hit["who"], re.I) else 1
        of_each.append([row_of(parts[n % len(parts)], len(known) + n) for n in range(max(1, many))])
        known += of_each[-1]
    rows = known
    call = lambda row, goods: f'make_shop(area="AREA", what="{row[2]}: {row[3]} who stands behind the {row[1]} Stall and sells {goods}")'.replace("\n", " ")
    calls = [", then ".join(call(row, hit["goods"]) for row in dict.fromkeys(its)) for hit, its in zip(hits, of_each)]
    some = [one for one in some if not any(lies(one, *hit.span()) for hit in hits)]
    count = next((hit for hit in [STALLS.search(wish)] if hit and demands.number(hit["many"], "x") > 1), None)
    if count and count.start() < hits[0].end("who"):  # "two market stalls. A stall sells ..": these are the two
        many, start, words = demands.number(count["many"], "x"), count.start(), wish[count.start():count.end("stalls")]
        some = [one for one in some if not (one.kind == "thing" and lies(one, start, start + len(words)))]
        some.append(Demand(words, "thing", many, start=start, place=place, how=", then ".join(stall(row, middle) for row in dict.fromkeys((rows + [ANY] * many)[:max(many, len(rows))]))))
    hows = []
    for hit, its, how in zip(hits, of_each, calls):
        if not count and not re.search(A_STALL, hit["who"], re.I):  # "another one" is a stall that nobody has named, and it has to stand there first
            how = ", then ".join([*(stall(row, middle) for row in dict.fromkeys(its)), how])
        hows.append(how)
        if re.search(A_STALL, hit["who"], re.I) and not (count and lies(Demand(count[0], "", start=count.start()), *hit.span("who"))):
            some.append(Demand(hit["who"], "thing", len(its), start=hit.start("who"), place=place, how=", then ".join(stall(row, middle) for row in dict.fromkeys(its))))
        words = wish[hit.end("who") if re.search(A_STALL, hit["who"], re.I) else hit.start("who"):hit.end()].strip()
        some.append(Demand(words, "shop", 1, start=hit.end() - len(words), place=place, how=how))
        for word, row in goods_in(hit["goods"]):
            if row not in its or not row[4]:
                continue
            some.append(Demand(word[0], "thing", 1, start=hit.start("goods") + word.start(), place=place, how=on_it(row, middle)))
    if who := SOMEBODY.search(wish, hits[0].end()):
        words = re.search(r"somebody|someone|an?\s+\w+", who[0], re.I)
        at = who.start() + words.start()
        some = [one for one in some if not (one.kind in ("person", "talk") and lies(one, at, who.end()))]
        some.append(Demand(words[0], "person", len(rows), start=at, place=place, how=", then ".join(hows)))
    return some


def stall(row, middle=""):
    near = f', next_to="{middle}"' if middle else ""
    lies = f" with {row[1].lower()}" if maker.understood(f"a {row[1]} stall").goods else ""  # on its boards
    return f'make_thing(what="a market stall{lies}", name="{row[1]} Stall", area="AREA"{near})'


def on_it(row, middle=""):
    """The call for what is sold at the stall of this row: made with it on its boards it lies there already, and a second loaf lay beside it on the cobbles"""
    made = stall(row, middle)
    return made if " stall with " in made else f'place(area="AREA", things=[{{"kind": "placeable", "what": "{row[4]}", "next_to": "{row[1]} Stall"}}])'


def stalls(rows, middle=""):
    """The calls for a stall of each row. Of several alike one is made, and the others are more of the same beside it"""
    calls = []
    for row in dict.fromkeys(rows):
        calls.append(stall(row, middle))
        if (more := rows.count(row) - 1) > 0:
            calls.append(f'place(area="AREA", things={json.dumps([{"kind": "placeable", "what": f"{row[1]} Stall", "next_to": middle or f"{row[1]} Stall"}] * more)})')
    return ", then ".join(calls)


GOODS_ON = re.compile(rf"\s+(?:with|full\s+of|of)\s+(?:(?:fresh|ripe|some|all\s+kinds\s+of)\s+)*[a-z]+(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)(?:fresh\s+)?(?:{'|'.join(said for _, said in maker.GOODS)})\b)*", re.I)


def laid_out(wish, some):
    """The demands of a wish, where "a stall with vegetables" is one of them with all of its words: make_thing puts them on its boards, and furnish has only a plain one"""
    out = list(some)
    for one in some:
        if one.kind != "thing" or one.about or not one.how.startswith("furnish(") or not re.search(rf"\b{A_STALL}$", one.words, re.I):
            continue
        more = next((hit[0] for hit in [GOODS_ON.match(wish, one.end)] if hit and maker.understood(one.words + hit[0]).goods), "")
        if more or maker.understood(one.words).goods:
            words, last = one.words + more, one.how.split("\n")[-1]
            out = [other for other in out if other is not one and not (more and one.end <= other.start < one.end + len(more))]
            out.append(one._replace(words=words, how=last.replace(one.words, words, 1)))
    return out


def shop(rows):
    """The calls that let them sell. rows: [(the name of who sells, the row of GOODS)]"""
    things = [{"kind": "merchant", "what": row[5], "next_to": name} for name, row in rows]
    talks = [f"write_conversation(name=\"{re.sub(r'[^a-z]+', '_', name.lower())[:11].strip('_')}_shop\", speaker=\"{name}\", lines=" + json.dumps([telling.line(row[6], telling.line("Show me what you have.", do=SCRIPT), telling.line("Not today."))])
             + ")" for name, row in rows]
    return ", then ".join([f"make_script(name=\"{SCRIPT}\", code={json.dumps(CODE)})", f'place(area="AREA", things={json.dumps(things)})', *talks])


def settles(wish, some):
    """demands.PLACED"""
    some = list(some)
    middle = next((hit[0].lower() for hit in [MIDDLE.search(wish)] if hit), "")
    lies = lambda one, start, end: one.start < end and start < one.start + len(one.words)
    said = [hit.span() for hit in STALL_SELLS.finditer(wish) if (first := re.search(rf"\b{A_STALL}\b", wish[:hit.end("who")], re.I)) and not of_animals(wish, first)]
    some = laid_out(wish, some)
    if said:
        some = behind_stalls(wish, some, middle)
    elif (hit := STALLS.search(wish)) and demands.number(hit["many"], "x") > 1 and not of_animals(wish, hit):
        many, named = demands.number(hit["many"], "x"), goods_in(hit["rest"])
        start, end = hit.start(), hit.end("stalls")
        its = maker.understood(wish[start:end]).goods.split()  # "two bakery stalls"
        rows = ([row for _, row in named] + [row_of(its[0]) if its and not named else ANY] * many)[:many]
        place = next((one.place for one in some if one.kind == "thing" and lies(one, start, end)), "")
        some = [one for one in some if not (one.kind == "thing" and lies(one, start, end))]
        some.append(Demand(wish[start:end], "thing", many, start=start, place=place, how=stalls(rows, middle)))
        for each, row in named:
            at = hit.start("rest") + each.start()
            some = [one for one in some if not (one.kind in ("thing", "looks") and lies(one, at, at + len(each[0])))]
            if row[4]:
                some.append(Demand(each[0], "thing", 1, start=at, place=place, how=on_it(row, middle)))
        if who := SOMEBODY.search(wish, hit.end("stalls")):
            some = [one for one in some if not (one.kind == "person" and lies(one, who.start(), who.end()))]
            folk = list(dict.fromkeys(rows))
            lines = "\\n".join(f"{row[2]}: {row[3]} stands behind the {row[1].lower()} stall" for row in folk)
            words = re.search(r"somebody|someone|an?\s+\w+", who[0], re.I)
            some.append(Demand(words[0], "person", len(folk), start=who.start() + words.start(), place=place, how=f'make_person(area="AREA", who="{lines}")'))
            sells = re.search(r"\b(?:really\s+)?sells?\b[^,.;]*", who[0], re.I)
            some.append(Demand(sells[0] if sells else "praises their goods", "talk", len(folk), "", who.start() + (sells.start() if sells else words.end() - words.start() + 6), place=place, how=shop([(row[2], row) for row in folk])))
    of_two = sum(bool(hit["stall"]) for hit in SELLS.finditer(wish)) > 1
    for hit in SELLS.finditer(wish):
        seller = next((one for one in reversed(some) if one.kind == "person" and one.many == 1 and one.start < hit.start() and not re.search(r"[.;!?\n]", wish[one.end:hit.start()])), None)
        if not seller or any(a < hit.end() and hit.start() < b for a, b in said) or hit["what"].lower() in ("them", "it", "goods", "well"):
            continue
        row = next((row for _, row in goods_in(hit["what"])), ANY)
        if hit["stall"] and of_two:  # each goes to his own
            some = [one._replace(how=re.sub(r"\bbehind the (?:stall|stand|booth)\b", f"behind the {row[1]} Stall", one.how)) if one is seller or one.kind == "doing" and one.about == seller.words else one for one in some]
        if hit["stall"]:
            at = hit.start("stall")
            some.append(Demand(hit["stall"], "thing", 1, start=at, place=seller.place, how=stall(row)))
            mine = len(some) - 1
            for n, one in enumerate(some):
                if one.kind == "thing" and at < one.start and re.match(r"[^.;!?\n]*\baround\s+(?:him|her)\b", wish[one.start:], re.I) and not re.search(r"[.;!?\n]", wish[at:one.start]):
                    some[n] = one._replace(how="place(area=\"AREA\", things=" + json.dumps([{"kind": "placeable", "what": one.words.split()[-1].rstrip("s").capitalize(), "next_to": f"{row[1]} Stall"}] * min(4, max(2, one.many))) + ")")
                    some[mine] = some[mine]._replace(how=f"{some[mine].how}, then {some[n].how}")  # crates stand in any yard, and then nobody would miss those around him
        if row[4]:
            some = [one for one in some if not (one.kind == "thing" and lies(one, hit.start("what"), hit.end("what")))]
            some.append(Demand(hit["what"], "thing", 1, start=hit.start("what"), place=seller.place, how=on_it(row) if hit["stall"] else f'place(area="AREA", things=[{{"kind": "placeable", "what": "{row[4]}", "next_to": "{telling.called(seller)}"}}])'))
        if not any(one.kind == "shop" and lies(one, hit.start(), hit.end()) for one in some):  # make_shop fills it with just these goods, and opens it
            some.append(Demand(f"sells {hit['what']}", "talk", 1, "", hit.start(), place=seller.place, how=shop([(telling.called(seller), row)])))
    return some


def checks(demand, files, areas):
    """demands.CHECKS: whether so many shops stand there, and somebody opens them"""
    if demand.kind == "thing" and not demand.about and re.search(rf"\b{A_STALL}\b", demand.words, re.I) and (goods := maker.understood(demand.words).goods):
        first = maker.understood(demand.words).called
        have = sum(first in called(entry).lower() for area in areas if f"{area}.git" in files for entry in demands.opened(files[f"{area}.git"]).get("Placeable List", ()))
        return (THERE, "") if have >= demand.many else None
    if demand.kind == "thing" and not demand.about and demand.many == 1 and re.match(r'make_thing\(what="a market stall\b', demand.how or ""):  # "sells bread at a stall": the market of the tileset has no room for it
        other = bool(re.match(r"(?:another|the\s+(?:other|next))\b", demand.words, re.I))  # besides the one that was said before
        have = sum(bool(re.search(rf"\b{A_STALL}\b", called(entry), re.I)) for area in areas if f"{area}.git" in files for entry in demands.opened(files[f"{area}.git"]).get("Placeable List", ()))
        return (THERE, "", None) if have > other else (MISSING, "no stall is there on which the goods could lie", None)  # three values: nobody else is asked, for the tile counts as a stall elsewhere
    if demand.kind == "thing" and not demand.about and (laid := LAID.match(demand.how or "")) and laid["code"] in {row[4] for row in GOODS}:  # what lies there for "wool" is called "Bolt of Cloth"
        return (THERE, "") if any(str(entry.get("TemplateResRef", "")).lower() == laid["code"] for area in areas if f"{area}.git" in files for entry in demands.opened(files[f"{area}.git"]).get("Placeable List", ())) else None
    if demand.kind != "talk" or demand.about or not re.search(r"\bsells?\b|\bpraises their goods\b", demand.words, re.I):
        return None
    shops = sum(len(demands.opened(files[f"{area}.git"]).get("StoreList", ())) for area in areas if f"{area}.git" in files)
    return (THERE, "") if shops >= demand.many and f"{SCRIPT}.ncs" in files else (MISSING, f"{shops} of {demand.many} shops stand there" if shops < demand.many else "nobody opens them")
