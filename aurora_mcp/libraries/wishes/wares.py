"""Whoever sells something in a wish: a stall with the goods on it, somebody behind it who praises them, a shop that opens, and the talk that opens it. Eight stalls with eight goods, or one merchant who sells
fish. For demands.PLACED and demands.CHECKS. The shops are the game's own ones that come nearest to the goods; what is in them the user changes in the toolset."""
import json
import re

import demands
import telling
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
SOMEBODY = re.compile(r"\beach\s+(?:one\s+)?(?:of them\s+)?(?:with|has)\s+(?:somebody|someone|an?\s+(?:seller|merchant|trader|vendor))\b[^.;!?\n]*", re.I)
SELLS = re.compile(rf"\bsells?\s+(?:(?:his|her|their|some|the|fresh)\s+)*(?P<what>[\w'-]+)(?:\s+(?:at|from|behind)\s+(?P<stall>(?:an?|the|his|her)\s+(?:[\w-]+\s+)?(?:stall|stand|booth|counter|table)))?", re.I)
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


def stall(row, middle=""):
    near = f', next_to="{middle}"' if middle else ""
    return f'make_thing(what="a market stall", name="{row[1]} Stall", area="AREA"{near})'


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
    if (hit := STALLS.search(wish)) and demands.number(hit["many"], "x") > 1 and not re.search(r"\b(?:horses?|stables?)\b", wish[max(0, hit.start() - 40):hit.end()], re.I):
        many, named = demands.number(hit["many"], "x"), goods_in(hit["rest"])
        rows = ([row for _, row in named] + [ANY] * many)[:many]
        start, end = hit.start(), hit.end("stalls")
        place = next((one.place for one in some if one.kind == "thing" and lies(one, start, end)), "")
        some = [one for one in some if not (one.kind == "thing" and lies(one, start, end))]
        some.append(Demand(wish[start:end], "thing", many, start=start, place=place, how=", then ".join(stall(row, middle) for row in dict.fromkeys(rows))))
        for each, row in named:
            at = hit.start("rest") + each.start()
            some = [one for one in some if not (one.kind in ("thing", "looks") and lies(one, at, at + len(each[0])))]
            if row[4]:
                some.append(Demand(each[0], "thing", 1, start=at, place=place, how=f'place(area="AREA", things=[{{"kind": "placeable", "what": "{row[4]}", "next_to": "{row[1]} Stall"}}])'))
        if who := SOMEBODY.search(wish, hit.end("stalls")):
            folk = list(dict.fromkeys(rows))
            lines = "\\n".join(f"{row[2]}: {row[3]} stands behind the {row[1].lower()} stall" for row in folk)
            words = re.search(r"somebody|someone|an?\s+\w+", who[0], re.I)
            some.append(Demand(words[0], "person", len(folk), start=who.start() + words.start(), place=place, how=f'make_person(area="AREA", who="{lines}")'))
            sells = re.search(r"\b(?:really\s+)?sells?\b[^,.;]*", who[0], re.I)
            some.append(Demand(sells[0] if sells else "praises their goods", "talk", len(folk), "", who.start() + (sells.start() if sells else words.end() - words.start() + 6), place=place, how=shop([(row[2], row) for row in folk])))
    for hit in SELLS.finditer(wish):
        seller = next((one for one in reversed(some) if one.kind == "person" and one.many == 1 and one.start < hit.start() and not re.search(r"[.;!?\n]", wish[one.end:hit.start()])), None)
        if not seller or hit["what"].lower() in ("them", "it", "goods", "well"):
            continue
        row = next((row for _, row in goods_in(hit["what"])), ANY)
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
            some.append(Demand(hit["what"], "thing", 1, start=hit.start("what"), place=seller.place, how=f'place(area="AREA", things=[{{"kind": "placeable", "what": "{row[4]}", ' + (f'"next_to": "{row[1]} Stall"' if hit["stall"] else f'"next_to": "{telling.called(seller)}"') + "}])"))
        if not any(one.kind == "shop" and lies(one, hit.start(), hit.end()) for one in some):  # make_shop fills it with just these goods, and opens it
            some.append(Demand(f"sells {hit['what']}", "talk", 1, "", hit.start(), place=seller.place, how=shop([(telling.called(seller), row)])))
    return some


def checks(demand, files, areas):
    """demands.CHECKS: whether so many shops stand there, and somebody opens them"""
    if demand.kind != "talk" or demand.about or not re.search(r"\bsells?\b|\bpraises their goods\b", demand.words, re.I):
        return None
    shops = sum(len(demands.opened(files[f"{area}.git"]).get("StoreList", ())) for area in areas if f"{area}.git" in files)
    return (THERE, "") if shops >= demand.many and f"{SCRIPT}.ncs" in files else (MISSING, f"{shops} of {demand.many} shops stand there" if shops < demand.many else "nobody opens them")
