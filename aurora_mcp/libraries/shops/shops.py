"""Makes and changes a shop: finds who keeps it, chooses what stands on its shelves for the level of the place, and lets it open: with a click on somebody who says nothing or one line, or with a line of a whole
conversation. What was put into a store by hand stays there. trading.py reads the sentence, goods.py chooses, counter.py writes the files, keeping.py remembers. Library "shops"."""
import collections
import math
import re
import statistics
from pathlib import Path
from typing import NamedTuple

from nwn import gff

import counter
import dialogs
import doing
import goods
import homemade
import hoard
import jobs
import keeping
import living
import meant
import naming
import responding
import trading
import wiring
import yardstick
from creatures import text
from jobs import full_names, names_of, spot_of
from module_check import load_gff, packed, variables_of, with_variables

SCRIPT = Path(__file__).with_name("scripts") / "au_shop"
SHOW, LEAVE = "Show me what you have.", "Nothing today."
COMMENT = "make_shop:"  # so begins the comment of a blueprint of ours. One without it belongs to the user and stays as it is
OF_NOBODY = 73  # creature items in baseitems.2da: a shop that buys only those buys nothing
MANY_AREAS = 12  # so many are looked at for the level of the module, if this one says nothing


class Site(NamedTuple):
    area: str
    title: str
    files: dict     # of the module
    root: dict      # the .git of this area
    yard: object    # yardstick.Yard
    wares: tuple    # of the game and the haks
    own: tuple      # of the module

    @property
    def all(self):
        return self.wares + self.own


# ---- who keeps it ----------------------------------------------------------------------------------------------------------
SEVERAL = re.compile(rf"(?:(?:the|all|both|some)\s+)*(?P<many>{'|'.join(word for word, n in naming.MORE.items() if n > 1 and ' ' not in word)}|\d+)?\s*", re.I)
SOMEBODY_NEW = re.compile(rf"(?:an?|another|one|some|{'|'.join(word for word, n in naming.MORE.items() if n > 1 and ' ' not in word)}|\d+)\s", re.I)


NAMED = re.compile(r"[A-Z][^:,]{1,40}:\s")  # "Toy Seller: a woman in green" is nobody but her: the Honey Seller beside her is a seller, too


def called(who):
    """What somebody may be called, the surest first: "Old Marta: a fat innkeeper in blue" -> ["Old Marta", "fat innkeeper", "innkeeper"]"""
    out = []
    for part in re.split(r"\s*[:,]\s*", re.sub(r"\ue200.*", "", who)):
        head = re.split(r"\s+(?:who|that|with|in|of|at|by|from|behind|near|next|beside)\b", part, maxsplit=1)[0]
        head = SEVERAL.sub("", re.sub(r"^(?:(?:an?|the|his|her|their|our|my|one|another|level|\d+)\s+)+", "", head, flags=re.I), count=1).strip()
        out += [head, naming.singular(head), naming.singular(head.split()[-1])] if head else []
    return list(dict.fromkeys(filter(None, out)))


def those_called(files, root, who):
    """The numbers in the Creature List of all whom these words can mean: by their name, else by the words that they were made from"""
    if NAMED.match(who):
        return [n for n, entry in enumerate(root.get("Creature List") or ()) if called(who)[0].lower() in map(str.lower, names_of(entry))]
    for name in called(who):
        if hits := living.those_called(root, name):
            return hits
    for name in called(who):
        hits = [n for n, one in enumerate(root.get("Creature List") or ()) if re.search(rf"\b{re.escape(name)}\b", made_as(files, one), re.I)]
        if hits:
            return hits
    return []


def made_as(files, entry):
    return ", ".join(jobs.made_as(files, entry))


def title_of(entry):
    return next(iter(full_names(entry)), "") or str(entry.get("Tag", "")) or "Somebody"


def keepers(site, who, again=""):
    """The numbers of those who keep the shop, [] if they are still to be made. again: the goods that were said, so the same sentence twice is one shop"""
    those = site.root.get("Creature List") or ()
    ours = [n for n, one in enumerate(those) if keeping.store_of(one)]
    if not who:
        some = ours or [n for n, one in enumerate(those) if goods.of_trade(" ".join(names_of(one))) or goods.of_trade(made_as(site.files, one))]
        if len(some) == 1:
            return some
        there = ", ".join(dict.fromkeys(title_of(those[n]) for n in some)) or "nobody"
        raise ValueError(f"It wasn't said who sells that. In {site.title} it could be: {there}. Say it so: \"{title_of(those[some[0]]) if some else 'a blacksmith'} sells swords and shields\"{'' if some else ', which makes them, too'}. Nothing was changed.")
    hits = those_called(site.files, site.root, who)
    many = SEVERAL.match(who)["many"]
    many = 1 if not many else int(many) if many.isdigit() else naming.MORE[many.lower()]
    if SOMEBODY_NEW.match(who):  # "a merchant who sells spices": one without a shop, or the very same said again. Two with other goods are two
        free = [n for n in hits if n not in ours] or [n for n in hits if n in ours and str(variables_of(those[n]).get(keeping.SELLS, "")).partition(" | ")[2] == again]
        return free[-many:]
    if re.match(r"(?:all|both|the\s+\w+s\b)", who, re.I) and naming.singular(called(who)[0]) != called(who)[0]:
        return hits
    return ([n for n in hits if n in ours] or hits)[-many:]


def elsewhere(site, who):
    """The other area where somebody of that name stands, or \"\" """
    for name in sorted(site.files):
        if name.endswith(".git") and name[:-4] != site.area and f"{name[:-4]}.are" in site.files and any(living.those_called(load_gff(site.files[name])[0], one) for one in called(who)[:1]):
            return name[:-4]
    return ""


# ---- for whom ------------------------------------------------------------------------------------------------------------------
def level_for(site, offer, had):
    """-> (the level that the goods are for, why)"""
    if offer.level:
        return offer.level, "as you said"
    if had:
        return had.level, "as before"
    if own := hoard.variable(site.root, yardstick.OURS):
        return int(own), "as this area is"
    if there := yardstick.level_there(site.root, site.files, yard=site.yard):
        return there, "by the fights in this area"
    others = [load_gff(data)[0] for name, data in sorted(site.files.items()) if name.endswith(".git") and name[:-4] != site.area]
    shops = lambda some: (had.level for root in some for one in root.get("Creature List") or () if (had := keeping.known(one)))
    for some, why in ((lambda: shops([site.root]), "as the other shop here is"), (lambda: (int(own) for root in others if (own := hoard.variable(root, yardstick.OURS)).isdigit()), "as the other areas are"),
                      (lambda: shops(others), "as the other shops of this module are"),
                      (lambda: (yardstick.level_there(root, site.files, yard=site.yard) for root in [one for one in others if one.get("Creature List") or one.get("Encounter List")][:MANY_AREAS]), "by the fights in the other areas")):
        if known := [level for level in some() if level]:
            return int(statistics.median_low(known)), why
    return 1, "nobody said one, and no area of this module is for a level yet"


# ---- what stands on the shelves ---------------------------------------------------------------------------------------------------
class Shop(NamedTuple):
    """A shop as it was found"""
    entry: object  # whoever keeps it
    name: str
    tag: str       # of its store
    place: int | None  # of that store in the StoreList of the area, None: there is none yet
    store: object
    ours: object   # its blueprint, if make_shop wrote that
    laid: dict     # what make_shop put into both: {code: how many, 0: it never runs out}
    had: object    # keeping.Kept, None if it is new or was made by hand


class Made(NamedTuple):
    told: list
    scripts: set  # of the library "life" that this needs
    new: dict     # {name: bytes} of new and changed files


def found(site, first):
    entry, stores = site.root["Creature List"][first], site.root.get("StoreList") or ()
    name, tag = title_of(entry), keeping.store_of(entry)
    place = next((n for n, one in enumerate(stores) if tag and str(one.get("Tag", "")) == tag), None)
    if place is None:
        return Shop(entry, name, tag or free_tag(site, name), None, None, None, {}, None)
    data = site.files.get(f"{file_of(stores[place])}.utm")
    ours = load_gff(data)[0] if data else None
    return Shop(entry, name, tag, place, stores[place], ours if ours and COMMENT in str(ours.get("Comment", "")) else None, keeping.laid_in(entry), keeping.known(entry, site.wares, site.own))


def file_of(store):
    return str(store.get("ResRef") or store.get("TemplateResRef") or "").lower()


def made(site, offer, said, numbers):
    """Fills the shop of these people, a new one or the one that they have. site.root is changed -> Made"""
    shop = found(site, numbers[0])
    if shop.had and not offer.said():
        raise ValueError(f"Nothing was understood that {shop.name}'s shop shall have or do: \"{shop.name} also sells ale\", \"{shop.name} no longer sells scrolls\", \"20 percent cheaper\". Nothing was changed.")
    some, less = wanted(site, shop, offer)
    level, why = level_for(site, offer, shop.had)
    each = offer.each if offer.each is not None else shop.had.each if shop.had else None
    out, extra, by, told = filled(site, shop, offer, some, less, each, level)
    if not out and not extra and not shop.had and shop.store is None and (instead := usually(site, shop, offer, some)):  # who sells only what nobody has, has a shop all the same
        some, lacks = [*some, *instead], told
        out, extra, by, told = filled(site, shop, offer, some, less, each, level)
        told += [f"instead of that {shop.name} sells {things_said(instead)}, as such people do"] * bool(out) if lacks else []
    if not out and not extra:
        raise ValueError(f"{'; '.join(told) or 'Nothing would be left to sell'}. {f'To close the shop say so: close the shop of {shop.name}' if shop.had else f'Say something else that {shop.name} sells'}. Nothing was changed.")
    trade = terms_of(site, shop, offer)
    new, scripts, opens = put_down(site, shop, out, extra, trade, said), set(), []
    keeps = {keeping.SELLS: keeping.written(level, each, some, less), keeping.LAID: keeping.of_laid({ware.code: many for ware, many in out.values() if ware.code not in extra})}
    new |= homemade.files(out, site.files)
    for n in numbers:
        needs, more, how = opened(site, site.root["Creature List"][n], shop.tag, offer.hours)
        with_variables(site.root["Creature List"][n], keeps)
        scripts |= needs
        new |= more
        opens.append(how)
    lines = [f"{shop.name} sells {things(len(out) + len(extra))}{' now' * (shop.store is not None)}, for level {level} ({why}):", *stocked(site, out, extra, by, trade[0]["MarkUp"])]
    lines.append(f"Prices are {trade[0]['MarkUp']} % of what a thing is worth. {bought(site, *trade)}")
    lines += [f"The game has no {one.lost or one.said}, so nobody can buy that yet. What you make with make_item can be sold: \"{shop.name} also sells ...\"" for one in (*offer.goods, *offer.more) if not one.title]
    lines += [f"The game has no {one.said}, so nobody can buy that yet." for one in (*offer.goods, *offer.more) if one.title and not by.get(one)]
    lines += [f"Tell the user: {line}." for line in told if not line.startswith("the game has nothing")]
    lines += [f"Not used: {one.lost!r} of {one.said!r}." for one in (*offer.goods, *offer.more) if one.lost and one.title] + [f"Not used: {offer.lost!r}."] * bool(offer.lost)
    return Made([*lines, *dict.fromkeys(opens)], scripts, new)


def usually(site, shop, offer, some):
    """[Good] that somebody sells who sells nothing of what was asked for: what belongs to their trade, else a bit of everything"""
    those = next(filter(None, map(goods.of_trade, (offer.who, " ".join(names_of(shop.entry)), made_as(site.files, shop.entry)))), [])
    return [one for one in those or [goods.good("goods for every day")] if one and one.title not in {old.title for old in some}]


def things_said(some):
    return ", ".join(one.title or one.said for one in some)


def wanted(site, shop, offer):
    """-> ([Good] that are sold from now on, [Good] that somebody took out)"""
    title, had = lambda one: one.title or one.said, shop.had
    if offer.goods or had:
        some = [*(offer.goods or had.goods)]
    else:  # nobody said what: by the trade, unless somebody filled the store by hand
        some = [] if shop.store is not None else next(filter(None, map(goods.of_trade, (offer.who, " ".join(names_of(shop.entry)), made_as(site.files, shop.entry)))), [])
    some += [one for one in offer.more if one.said not in {old.said for old in some}]
    if not some and shop.store is None:
        raise ValueError(f"It wasn't said what {shop.name} sells: \"{shop.name} sells swords and shields\". Nothing was changed.")
    back, out = {title(one) for one in (*offer.goods, *offer.more)}, {title(one) for one in offer.less}
    return [one for one in some if title(one) not in out], [one for one in (had.less if had and not offer.goods else ()) if title(one) not in back] + [*offer.less]


def filled(site, shop, offer, some, less, each, level):
    """What lies in it from now on -> ({code: (Ware, how many, 0: it never runs out)}, {code: [its entries]} that somebody put there by hand, {what was said: its codes}, [what to tell])"""
    out, by, told = {}, {}, []
    gone = {ware.code for one in less for ware in goods.those_of(one, site.all)}
    for one in some:
        stock = goods.stock(one, site.all, site.yard, level, goods.seeded(shop.tag, level, one.said))
        told += stock.told
        by[one] = [ware.code for ware, _ in stock.wares if ware.code not in gone]
        for ware, many in stock.wares:
            if ware.code not in gone:
                had = out.get(ware.code)
                out[ware.code] = ware, each if each is not None else 0 if not many or had and not had[1] else many + (had[1] if had else 0)
    extra, away = {}, set()
    for store in filter(None, (shop.ours, shop.store)):  # the user may have changed either of them, and the one that stands there counts more
        theirs, gone = by_hand(store, shop.laid)
        extra, away = extra | theirs, (away | gone) - theirs.keys()
    named = {code for one in (*offer.goods, *offer.more) if len(one.codes) == 1 for code in by.get(one, ())}  # who says the name of a thing wants it back
    dropped = {ware.code for one in offer.less for ware in goods.those_of(one, site.all)}
    return {code: row for code, row in out.items() if code not in away - named}, {code: those for code, those in extra.items() if code not in dropped}, by, told


def by_hand(store, laid):
    """What somebody has changed in a store since that was laid into it -> ({code: [its entries]} that they put there or made more or less of, {codes that they took away}). In a store that isn't ours all is theirs"""
    now, entries = counter.there(store), collections.defaultdict(list)
    for page in store.get("StoreList") or ():
        for one in page.get("ItemList") or ():
            entries[counter.code_of(one)].append(one)
    return {code: entries[code] for code, many in now.items() if laid.get(code) != many}, laid.keys() - now.keys()


def terms_of(site, shop, offer):
    """-> (what the store asks and pays, the kinds of things that it only buys, those that it doesn't buy)"""
    store = shop.store or {}
    terms = counter.terms(store)
    if offer.asks or offer.times:
        terms["MarkUp"] = offer.asks or max(1, round(terms["MarkUp"] * offer.times))
    if offer.pays:
        terms["MarkDown"], terms["BM_MarkDown"] = offer.pays, min(terms["BM_MarkDown"], offer.pays)
    said = {"StoreGold": offer.gold, "MaxBuyPrice": offer.most, "IdentifyPrice": offer.knows, "BlackMarket": offer.stolen}
    terms |= {field: int(value) for field, value in said.items() if value is not None}
    only, never = ({int(one["BaseItem"]) for one in store.get(field) or ()} for field in ("WillOnlyBuy", "WillNotBuy"))
    kinds = lambda some: {ware.kind for one in some for ware in goods.those_of(one, site.wares)}
    if offer.pays == 0:
        only, never = {OF_NOBODY}, set()
    elif offer.only is not None:
        only, never = kinds(offer.only), set()
    elif offer.pays:  # "pays 40 percent" of what? So it buys again
        only -= {OF_NOBODY}
    if only and offer.never:  # a store has one of both lists: what it only buys gets shorter then, and nothing left there isn't "all"
        return terms, only - kinds(offer.never) or {OF_NOBODY}, set()
    return terms, only, never | kinds(offer.never)


def put_down(site, shop, out, extra, trade, said):
    """Writes the store that stands beside its keeper, and the blueprint of a new one -> {name: bytes}"""
    order = sorted(out.values(), key=lambda row: (row[0].lies, row[0].price, row[0].name))
    kinds = {ware.code: ware.kind for ware in site.all}
    rows = [(ware.code, ware.kind, not many) for ware, many in order if ware.code not in extra for _ in range(max(1, many))]
    rows += [(code, kinds.get(code, int(one.get("BaseItem", 0))), int(one.get("Infinite", 0))) for code, those in extra.items() for one in those]
    laid = counter.laid(rows, counter.sizes(site.yard.tables("baseitems")))
    old = shop.store or {}
    file = file_of(old) or meant.file_name(f"shop {shop.name}", {one[:-4] for one in site.files})
    title = next(iter(full_names(old)), "Shop") if old else f"{shop.name}'{'s' * (not shop.name.endswith('s'))} Shop"
    common = counter.fields(title, file, shop.tag, *trade) | {field: old[field] for field in ("OnOpenStore", "OnStoreClosed", "VarTable") if field in old}  # what else somebody has set there
    beside = old or shop.entry
    standing = counter.standing(common, laid, *spot_of(beside), float(beside.get("ZPosition", 0.0)))
    counter.put_back(standing, extra)
    stores = site.root.setdefault("StoreList", gff.List())
    if old:
        stores[shop.place] = standing
    else:
        stores.append(standing)
    return {f"{file}.utm": counter.blueprint(common, laid, f"{COMMENT} {said}")} if shop.ours or not old else {}  # a blueprint that somebody made by hand stays as they made it


# ---- what is told of it ------------------------------------------------------------------------------------------------------------
def number(value):
    return f"{value:,}"


def things(many):
    return f"{many} different things" if many != 1 else "one thing"


def stocked(site, out, extra, by, asks):
    """What lies there, a line for each thing that was asked for"""
    lines, cost = [], lambda ware: number(max(1, math.ceil(ware.price * asks / 100)))
    for one, codes in by.items():
        if some := sorted((out[code] for code in codes if code in out), key=lambda row: row[0].price):
            few = ", ".join(f"{f'{many} x ' * (many > 1)}{ware.name} for {cost(ware)}" for ware, many in some[:4])
            all_ = sum(many for _, many in some)
            lines.append(f"- {one.said}: {few}" if len(some) < 5 else f"- {one.said}: {f'{all_} in all, {len(some)} different ones' if all_ > len(some) else len(some)}, from {some[0][0].name} for {cost(some[0][0])} gold to {some[-1][0].name} for {cost(some[-1][0])}")
    if extra:
        lines.append(f"- as before, put there by hand: {', '.join(sorted(name_of(site, code) for code in extra)[:6])}{f' and {len(extra) - 6} more' * (len(extra) > 6)}")
    never, counted = sum(not many for _, many in out.values()), {many for _, many in out.values() if many}
    rest = "there is one each" if counted == {1} else "there is only so much"
    return lines + ["Nothing of it ever runs out." if not counted else f"{never} of these things never run{'s' * (never == 1)} out, of the others {rest}." if never else f"Of all this {rest}."] * bool(out)


def name_of(site, code):
    return next((ware.name for ware in site.all if ware.code == code), code)


def bought(site, terms, only, never):
    """What players can sell there, in words"""
    if only == {OF_NOBODY}:
        return "It buys nothing."
    knows = terms["IdentifyPrice"]
    folders = lambda kinds: ", ".join(those[:6] + [f"{len(those) - 6} more kinds"] * (len(those) > 6)) if (those := kinds_in_words(site.wares, kinds)) else "other things"
    return "".join((f"For what players bring it pays {terms['MarkDown']} %", f", {number(terms['MaxBuyPrice'])} gold at most for one thing" * (terms["MaxBuyPrice"] >= 0), f", and has {number(terms['StoreGold'])} gold in all" * (terms["StoreGold"] >= 0),
                    f"; it buys only {folders(only)}" * bool(only), f"; it buys no {folders(never)}" * bool(never), "; stolen goods, too" * bool(terms["BlackMarket"]),
                    ". Nobody identifies things there" if knows < 0 else f". Identifying costs {knows} gold" * (knows != counter.USUAL["IdentifyPrice"]), "."))


def kinds_in_words(wares, kinds):
    """Rows of baseitems.2da as people say them: all that is a weapon -> ["weapons"], and the rest by its folders in the palette"""
    out, left = [], set(kinds)
    for one in goods.KINDS:
        all_ = {ware.kind for ware in wares if one.lies and re.search(one.lies, ware.path)}
        if all_ and all_ <= set(kinds) and all_ & left:
            out.append(one.title)
            left -= all_
    return out + sorted({ware.lies.split(" > ")[-1].lower() for ware in wares if ware.kind in left})


def free_tag(site, name):
    """A tag for the store that nothing in the module has yet: scripts find it by that"""
    stem = f"SHOP_{re.sub(r'[^A-Z0-9]+', '_', meant.file_name(name).upper()).strip('_')}"
    there = b"".join(data for file, data in site.files.items() if file.endswith((".git", ".utm"))).upper()
    return next(tag for n in range(1, 999) if (tag := stem if n == 1 else f"{stem}_{n}").encode() not in there)


# ---- how it opens -------------------------------------------------------------------------------------------------------------
# What a player says who wants to buy something. A conversation that has such a line already gets no second one
WANTS_IT = re.compile(r"\b(?:your\s+(?:wares|goods|shop|store|stock|prices|selection)|(?:do|can|could|would|will)\s+you\s+(?:also\s+)?(?:sell|have\s+(?:for|on)\s+sale)|what\s+(?:do\s+you\s+have|have\s+you\s+got|are\s+you\s+selling)|"
                      r"(?:want|like|wish|came|here)\s+to\s+(?:buy|trade|shop)|let'?s\s+trade|(?:show\s+me|let\s+me\s+see)\s+(?:what|your)|anything\s+for\s+sale)\b", re.I)


def opened(site, entry, tag, hours=""):
    """Lets a click or a line of their conversation open the store -> (the scripts of the library "life" that this needs, {name: bytes} of changed files, how)"""
    name, talk = title_of(entry), str(entry.get("Conversation") or "").lower()
    held = {one: value for one, value in wiring.off(entry).items() if one != keeping.CLICK and not (hours and one in ("AU_OPEN", "AU_CLOSED"))}
    held |= responding.open_from(hours) if hours and hours != trading.ALWAYS else {}
    when = f" It is open from {wiring.span(held['AU_OPEN'])}{', and at other times they say: ' + str(held['AU_CLOSED']) if held.get('AU_CLOSED') else '.'}" if held.get("AU_OPEN") else ""
    if not whole_talk(site.files, entry):
        wiring.on(entry, held | {keeping.CLICK: tag})
        with_variables(entry, {}, lambda one: one == keeping.STORE)
        return wiring.scripts(entry), {}, f"A click on {name} opens the shop{', and they say their line with it' * bool(talk)}.{when}"
    wiring.on(entry, held)
    with_variables(entry, {keeping.STORE: tag})
    data, line = with_line(site.files[f"{talk}.dlg"])
    file, copied = talk, ""
    if data != site.files[f"{talk}.dlg"] and talk_shared(site, entry, talk):
        file = meant.file_name(f"{name} shop", {one[:-4] for one in site.files})
        entry["Conversation"] = gff.ResRef(file)
        copied = f" That conversation belongs to others as well, so {name} has a copy of it now: {file}."
    return wiring.scripts(entry), {f"{file}.dlg": data, **script_files()}, f"In the conversation with {name} players can say \"{line}\", and the shop opens.{copied}{when}"


def talks(work, name):
    """jobs.TALKS: whoever keeps a shop that opens with a click has another conversation now. If it is a whole one, a line of it opens the shop from now on: behind an open shop nobody would hear a word of it"""
    told = []
    for file in [file for file, data in sorted(work.drv.check.files().items()) if file.endswith(".git") and keeping.CLICK.encode() in data and name.encode() in data.lower()]:
        plan = work.plan()
        files, area = plan.drv.check.files(), file[:-4]
        root, kind = load_gff(files[file])
        those = [one for one in root.get("Creature List") or () if str(one.get("Conversation") or "").lower() == name and variables_of(one).get(keeping.CLICK) and whole_talk(files, one)]
        for entry in those:
            scripts, new, how = opened(Site(area, area, files, root, None, (), ()), entry, keeping.store_of(entry))
            plan.drv.check.kept |= new | life_files(scripts)
            told.append(how)
        if those:
            plan.drv.check.kept[file] = packed(root, kind)
            told += work.brought(plan, area)
    return told


def whole_talk(files, entry):
    """Whether somebody has more to say than one line"""
    talk = f"{str(entry.get('Conversation') or '').lower()}.dlg"
    lines = dialogs.lines_in(files[talk]) if talk in files else []
    return len(lines) > 1 or bool(lines and lines[0]["replies"])


def script_files():
    """{name: bytes} of the script behind that line, as it was written and as it was compiled"""
    return {f"{SCRIPT.name}.nss": SCRIPT.with_suffix(".nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT.name}.ncs": SCRIPT.with_suffix(".ncs").read_bytes()}


def talk_shared(site, entry, talk):
    """Whether others have the same conversation, who sell nothing"""
    those = [one for file, data in site.files.items() if file.endswith(".git") for one in (site.root if file == f"{site.area}.git" else load_gff(data)[0]).get("Creature List") or ()]
    return any(one is not entry and str(one.get("Conversation") or "").lower() == talk and not variables_of(one).get(keeping.STORE) for one in those)


def with_line(data):
    """A conversation in which a player can ask for the wares: by a line that is there already, else by a new one at its beginning -> (the file, that line). Nothing else in it is changed"""
    lines, asking = dialogs.lines_in(data), {}
    if had := next((line["text"] for line in dialogs.every(lines) if line["do"] == SCRIPT.name), ""):
        return data, had

    def seek(some, npc=True):
        """Of several in a row only the last one opens it: "What do you sell?" - "Swords. Will you see them?" - "Show me what you have." """
        hits = False
        for line in some:
            below = seek(line["replies"], not npc)
            if not npc and not below and not line["do"] and WANTS_IT.search(line["text"]):
                asking[line["at"][1]] = line["text"]
                below = True
            hits |= below
        return hits
    seek(lines)
    root, kind = load_gff(data)
    answers = root.setdefault("ReplyList", gff.List())
    if asking:
        for n in asking:
            answers[n]["Script"] = gff.ResRef(SCRIPT.name)
        return packed(root, kind), next(iter(asking.values()))

    def reply(words, script=""):
        answers.append(gff.Struct(len(answers), Animation=gff.Dword(0), AnimLoop=gff.Byte(1), Text=text(words), Script=gff.ResRef(script), ActionParams=gff.List(), Delay=gff.Dword(0xFFFFFFFF), Comment=gff.CExoString(""), Sound=gff.ResRef(""),
                                  Quest=gff.CExoString(""), EntriesList=gff.List()))
        return len(answers) - 1
    show, leave = reply(SHOW, SCRIPT.name), None
    link = lambda index: gff.Struct(0, Index=gff.Dword(index), Active=gff.ResRef(""), ConditionParams=gff.List(), IsChild=gff.Byte(0))
    for n in dict.fromkeys(int(one["Index"]) for one in root.get("StartingList") or ()):
        links = [*(root["EntryList"][n].get("RepliesList") or ())]
        ends = [links.pop()] if links and not answers[int(links[-1]["Index"])].get("EntriesList") else []  # "Goodbye." stays the last one
        if not links and not ends:
            leave = reply(LEAVE) if leave is None else leave
            ends = [link(leave)]
        root["EntryList"][n]["RepliesList"] = gff.List([gff.Struct(k, **one) for k, one in enumerate([*links, link(show), *ends])])
    return packed(root, kind), SHOW


def without_line(data):
    """The same without a line that opens a shop: ours goes, one that the user wrote stays and only talks"""
    root, kind = load_gff(data)
    answers = root.get("ReplyList") or ()
    mine = {n for n, one in enumerate(answers) if str(one.get("Script", "")).lower() == SCRIPT.name}
    ours = {n for n in mine if next(iter(answers[n]["Text"].entries.values()), "") == SHOW and not answers[n].get("EntriesList")}
    for n in mine:
        answers[n]["Script"] = gff.ResRef("")
    for one in root.get("EntryList") or ():
        if links := one.get("RepliesList"):
            one["RepliesList"] = gff.List([gff.Struct(k, **link) for k, link in enumerate(link for link in links if int(link["Index"]) not in ours)])
    return packed(root, kind)


# ---- closing and telling ---------------------------------------------------------------------------------------------------------
def closed(site, numbers):
    """Takes the shop away again. What somebody says and does stays -> Made"""
    those, told, gone = site.root["Creature List"], [], set()
    for entry in (those[n] for n in numbers):
        if not (tag := keeping.store_of(entry)):
            told.append(f"{title_of(entry)} has no shop.")
            continue
        gone.add(tag)
        wiring.on(entry, {one: value for one, value in wiring.off(entry).items() if one not in (keeping.CLICK, "AU_OPEN", "AU_CLOSED")})
        with_variables(entry, {}, lambda one: one in (keeping.SELLS, keeping.STORE, keeping.LAID))
        told.append(f"{title_of(entry)} sells nothing any more. The blueprint of the shop stays in the palette.")
    gone -= {keeping.store_of(one) for one in those}  # of two who sell the same the other one goes on
    site.root["StoreList"] = gff.List([one for one in site.root.get("StoreList") or () if str(one.get("Tag", "")) not in gone])
    talks = {f"{str(those[n].get('Conversation') or '').lower()}.dlg" for n in numbers} & site.files.keys()
    talks -= {f"{str(one.get('Conversation') or '').lower()}.dlg" for one in those if keeping.store_of(one)}
    return Made(told, set(), {name: without_line(site.files[name]) for name in talks if any(line["do"] == SCRIPT.name for line in dialogs.every(dialogs.lines_in(site.files[name])))})


def listed(site, who=""):
    """What is sold in this area, and by whom -> [lines]"""
    out, by = [], collections.defaultdict(list)
    stores = {str(one.get("Tag", "")): one for one in site.root.get("StoreList") or ()}
    some = those_called(site.files, site.root, who) if who else None
    for n, entry in enumerate(site.root.get("Creature List") or ()):
        if (tag := keeping.store_of(entry)) in stores and (some is None or n in some):
            by[tag].append(entry)
    for tag, those in by.items():
        there, had, terms = counter.there(stores[tag]), keeping.known(those[0]), counter.terms(stores[tag])
        names, title = sorted(name_of(site, code) for code in there), " and ".join(dict.fromkeys(map(title_of, those)))
        out.append(f"{title}{f' ({len(those)})' * (len(those) > 1)} sell{'s' * (len(those) == 1)} {things(len(there))}{f' ({keeping.tells(those[0])[0][1]})' if had else ''}: {', '.join(names[:12])}{f' and {len(names) - 12} more' if len(names) > 12 else ''}.")
        out.append(f"Prices are {terms['MarkUp']} % of what a thing is worth. {bought(site, terms, *({int(one['BaseItem']) for one in stores[tag].get(field) or ()} for field in ('WillOnlyBuy', 'WillNotBuy')))}")
    out += [f"A store that nobody here opens: {next(iter(full_names(one)), tag)}, {things(len(counter.there(one)))}." for tag, one in stores.items() if tag not in by and some is None]
    return out or [f"{who[:1].upper() + who[1:] if who else 'Nobody in ' + site.title} {'sells nothing' if who else 'keeps a shop'}. make_shop(area, \"{who or 'a blacksmith'} sells swords and shields\") makes one."]


# ---- whoever is still to be made ---------------------------------------------------------------------------------------------------
def may_be_made(site, offer):
    """Whether make_shop makes this keeper by itself: "a stout blacksmith", or "the smith" where no area has one. "Berta" says too little of who she is"""
    return bool(SOMEBODY_NEW.match(offer.who) or trading.somebody(offer.who) and not elsewhere(site, offer.who))


WITH_NAME = re.compile(r"(?P<who>(?:[a-z][\w'-]*\s+)+)(?<!from )(?<!of )(?<!in )(?<!at )(?<!near )(?<!called )(?<!named )(?P<name>[A-ZÀ-Þ][\w'-]*(?:\s+[A-ZÀ-Þ][\w'-]*)*)")


def as_new(who):
    """How somebody is asked for who is still to be made: "the smith" is a smith, and "the merchant Ada" is Ada, a merchant"""
    who = re.sub(r"^(?:the|his|her|their|our|my)\s+", "a ", who, flags=re.I)
    who = re.sub(r"^a\s+(?=[aeiou])", "an ", who, flags=re.I)
    return f"{hit['name']}: {hit['who'].strip()}" if (hit := WITH_NAME.fullmatch(who[:1].lower() + who[1:])) else who


def those_new(before, now):
    """The numbers of all who came since. Whoever is new stands at the end"""
    first, last = len(before.root.get("Creature List") or ()), len(now.root.get("Creature List") or ())
    if last <= first:
        raise ValueError(f"Nobody was made who could keep the shop in {now.title}. Nothing more was changed.")
    return [*range(first, last)]


def nobody(site, who):
    there = ", ".join(dict.fromkeys(title_of(one) for one in site.root.get("Creature List") or ())) or "nobody"
    if other := elsewhere(site, who):
        return f"{who[:1].upper() + who[1:]} stands in {other}, not in {site.title}: call it with area=\"{other}\". Nothing was changed."
    return f"Nobody in {site.title} is called {who!r}. There are: {there}. Whoever is still to be made needs a few words: \"{who if ' ' not in who else 'Berta'}, a stout innkeeper, sells ale\". Nothing was changed."


def asked(what):
    """Whom a question is about: "what does the smith sell?" -> "the smith", "" for the whole area"""
    hit = re.search(r"\b(?:does|do|is|has|have)\s+(?P<who>(?:the\s+)?[\w' -]{2,40}?)\s+(?:sell|selling|offer|have|got)\b", what, re.I) or trading.SHOP_OF.search(what)
    return "" if not hit or trading.NOBODY.fullmatch(hit["who"]) else hit["who"]


def life_files(names):
    return doing.script_files(names) if names else {}
