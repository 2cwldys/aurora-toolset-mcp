"""Shops in a wish, and whether somebody keeps one: for demands.WHOLE, demands.CHECKS and shelf.Tool.takes. What the words mean trading.py reads, here as in make_shop. Library "shops"."""
import re

import creatures
import furniture
import keeping
import trading
from demands import MISSING, THERE, WRONG, Demand, opened


def named(who):
    """Whether these words name somebody: "the smith" does, "she" and "somebody" do not"""
    return bool(who) and not trading.NOBODY.fullmatch(who)


def hears(wish, so_far=()):
    """demands.WHOLE. Who keeps the shop stays with the rest of the wish: of "a stout blacksmith who sells weapons and armor" the smith is somebody to be made"""
    done, said = 0, []
    for one in trading.begun(wish):
        end, offer = trading.follow(wish, one.at) if one.start >= done else (0, None)
        if offer and offer.goods:
            words = wish[one.start:end].rstrip(" ,")
            done = one.start + len(words)
            said.append((one.start, words, "" if named(one.who) else keeper_in(wish[:one.start])))
    for hit in trading.FOR_SALE.finditer(trading.SAID.sub(lambda quote: "_" * len(quote[0]), wish)):  # "with swords and shields for sale"
        end, some = trading.listed(wish, hit.start("goods"), (), ())
        if some and end >= hit.end("goods") and not any(start < hit.end() and start + len(words) > hit.start() for start, words, _ in said) and not trading.NOT_SO.search(wish[:hit.start("goods")]):
            start = hit.end() - len(re.sub(r"^\s*,?\s*(?:(?:and|but)\s+)?", "", hit[0], flags=re.I))
            said.append((start, wish[start:hit.end()], keeper_in(wish[:start]) or "a merchant"))
    call = lambda words, about: "make_shop(area=\"AREA\", what=\"{}\")".format(sentence(words, about).replace('"', "'"))
    return [Demand(words, "shop", 1, "", start, how=call(words, about)) for start, words, about in sorted(said)]


BEFORE = re.compile(r"[.;!?\n]\s*|,\s*(?:and\s+)?(?=(?:an?|the|one|two|three|four|five|six|some|several|\d+|his|her|their)\s|(?-i:[A-Z])[\w' -]{1,30}:\s)|"
                    r"\b(?:and|with|where|but|then|plus|by|in|at)\s+(?=(?:an?|the|one|two|three|four|five|six|some|several|\d+)\s|(?-i:[A-Z])[\w' -]{1,30}:\s)", re.I)


def keeper_in(before):
    """Who is spoken of right before "who sells ..": "a tavern with a stage, a fat innkeeper with a red beard" -> "a fat innkeeper with a red beard" """
    text = trading.SAID.sub(lambda said: "_" * len(said[0]), before)
    starts = sorted({0, *(hit.end() for one in (BEFORE, STANDS) for hit in one.finditer(text))})
    tidy = lambda start: re.sub(r"[\s,]*(?:\b(?:and|but))?[\s,]*$", "", before[start:]).strip(" ,")
    start = next((start for start in reversed(starts) if tidy(start) and trading.somebody(tidy(start))), starts[-1])
    called = CALLED.search(text[:start])  # "Hilda, a blacksmith" is one of several blacksmiths, maybe
    return tidy(called.start("name") if called else start)


NAME = r"(?P<name>(?!(?:An?|The|His|Her|Their|One|Two|Three|Four|Five|Six|And|But|With|In|At)\b)[A-Z][\w'-]*(?:\s+(?:(?:of|the|von|van|de)\s+)?[A-Z][\w'-]*)*)"
STANDS = re.compile(r"\b(?:stands?|sits?|waits?|works?|lives?|leans?)\s+(?=(?:an?|the|one|two|three|his|her|their)\s|(?-i:[A-Z])[\w'-]+(?:\s|,|$))", re.I)  # "at the door stands an innkeeper": who it is comes last
CALLED = re.compile(rf"(?:^|[.;:!?\n,]\s*|\b(?:and|with|where|but|then|plus|by|in|at|of)\s+){NAME}\s*,\s*$")
CALLED_FIRST = re.compile(rf"{NAME}\s*[,:]\s")
MORE_THAN_A_NAME = re.compile(r"[:,]|\bwho\b", re.I)  # "Berta: an innkeeper in blue who sells ale"


def sentence(words, about):
    """The words for make_shop: "who sells swords" says nothing without the smith before it"""
    if not about:
        return words
    rest = re.sub(rf"^(?:{trading.RELATIVE}|{trading.HE}\s+)", "", words, flags=re.I)
    rest = f"sells {hit['goods']}" if (hit := trading.FOR_SALE.fullmatch(rest)) else re.sub(r"^selling\b", "sells", rest, flags=re.I)
    return f"{about} {'who ' * bool(MORE_THAN_A_NAME.search(about))}{rest}"


def takes(pieces, where):
    """shelf.Tool.takes: the words about a shop that make_person or another tool of the engine got"""
    said = ", ".join(pieces)
    those = hears(said)
    if not where["area"] or not those or where.tool == "new_area" and where.alone:  # nobody is there yet: what is left over then, "a blacksmith who sells weapons", makes the smith as well
        return None
    whole = those[0].start or any(one.start == 0 and named(one.who) for one in trading.begun(said)[:1])  # they say themselves whose shop it is
    about = keeper_in(where.before)
    if where.tool == "make_person" and (called := CALLED_FIRST.match(about)):  # Hilda stands there by then, and her name is enough
        about = called["name"]
    return {"area": where["area"], "what": said if whole else sentence(said, about)}


def checks(demand, files, areas):
    """demands.CHECKS: whether somebody there keeps a shop with these goods"""
    if demand.kind != "shop":
        return None
    asked = trading.read(sentence(demand.words, "somebody")).goods
    best = MISSING, "nobody there keeps a shop yet"
    for root in (opened(files[f"{area}.git"]) for area in areas if f"{area}.git" in files):
        stores = {str(one.get("Tag", "")): [item for page in one.get("StoreList") or () for item in page.get("ItemList") or ()] for one in root.get("StoreList") or ()}
        for entry in root.get("Creature List") or ():
            if (tag := keeping.store_of(entry)) not in stores:
                continue
            had = keeping.known(entry)
            titles = {name for one in had.goods if one.title for name in (one.title, one.said)} if had else set()  # one without a title was asked for, and the game has none of it
            there = {furniture.one_of(word) for item in stores[tag] for word in re.findall(r"[a-z]+", creatures.called(item).lower())} if had and any(not one.title for one in had.goods) else set()  # fish is no kind of goods, but one thing of the game is called so
            missing = [one.said for one in asked if not {one.title or one.said, one.said} & titles and furniture.one_of(one.said.lower().split()[-1]) not in there] if had else []  # what a shop made by hand has the user knows best
            if stores[tag] and not missing:
                return THERE, ""
            best = WRONG, f"this shop sells {', '.join(sorted(titles)[:4]) or 'other things'}, and no {' and no '.join(missing)}" if stores[tag] else "the shop is empty"
    return best
