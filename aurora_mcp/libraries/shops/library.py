"""Shops from a sentence: what this library brings along. trading.py reads the words, goods.py chooses what is sold, shops.py makes it: a store beside its keeper, for the level of the place, which it learns from the
library "levels". How a click opens it comes from the library "life"."""
import demands
import forsale
import goods
import jobs
import keeping
import scenes
import shops
import trading
import yardstick
from jobs import names_of
from module_check import load_gff, packed
from shelf import Library, bench


def shop_of(built, who):
    """What lies in the store of somebody of that name in a saved module: {code: how many}"""
    import counter
    out = {}
    for name, data in built.files.items():
        if name.endswith(".git"):
            root = load_gff(data)[0]
            stores = {str(one.get("Tag", "")): one for one in root.get("StoreList") or ()}
            for one in root.get("Creature List") or ():
                if (store := stores.get(keeping.store_of(one))) is not None and any(who in called for called in names_of(one)):
                    out |= counter.there(store)
    return out


here = Library(__file__, "1.0", "shops from a sentence: who sells what, for which level, and at which price",
               words=r"\b(?:shops?|stores?|merchants?|sells?|selling|(?:for|on) sale|traders?|wares|vendors?|buys?|prices?)\b",
               parts=[["a shop", r"\b(?:sells?|selling|(?:for|on) sale|merchants?|traders?|vendors?|shopkeepers?)\b", "make_shop(area, the user's words about who sells what)"]],
               needs=("levels", "life"),
               tries=[("a small smithy with a blacksmith who sells weapons and armor", {
                   "a smith": lambda old, new: bool(new.who("smith")),
                   "with something to sell": lambda old, new: len(shop_of(new, "smith")) > 20}),
                      ("the smith also sells ten healing potions, and everything is 20 percent cheaper", {
                          "still one smith": lambda old, new: len(new.who("smith")) == 1,
                          "potions came to it": lambda old, new: len(shop_of(new, "smith")) > len(shop_of(old, "smith"))})])


@here.tool(whole=True, takes=forsale.takes, doing="Fills a shop in {area}", looks=lambda given: bool(trading.ASKS.search(given.get("what") or "")))
def make_shop(area: str, what: str) -> str:
    """A shop in the user's words. "a blacksmith who sells weapons and armor" makes the smith if nobody there is one, and fills the shop for the level of the area. Then "she also sells ten healing potions", "no
    scrolls", "for level 8", "20 percent cheaper", "buys stolen goods and has 500 gold", "what does he sell?", "close the shop"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    code = work.area(area)

    def site(files):
        return shops.Site(code, work.shown_name(code) or code, files, load_gff(files[f"{code}.git"])[0], yardstick.Yard(haks), goods.of_the_game(haks) + goods.HOMEMADE, tuple(goods.of_the_module(files)))
    if trading.ASKS.search(what):
        return "\n".join(shops.listed(site(work.drv.check.files()), shops.asked(what)))
    plan = work.plan()  # which saves what the user has open
    there, told = site(plan.drv.check.files()), []
    offer = trading.read(what, there.wares, there.own)
    numbers = shops.keepers(there, offer.who, keeping.written(0, offer.each, offer.goods).partition(" | ")[2])
    if not numbers:
        if offer.closes or not shops.may_be_made(there, offer):
            raise ValueError(shops.nobody(there, offer.who))
        told.append(bench.first("make_person", who=shops.as_new(offer.who), area=area))
        before, plan = there, work.plan()
        there = site(plan.drv.check.files())
        numbers = shops.those_new(before, there)
    made = shops.closed(there, numbers) if offer.closes else shops.made(there, offer, what, numbers)
    plan.drv.check.kept |= {f"{code}.git": packed(there.root, load_gff(there.files[f"{code}.git"])[1])} | made.new | shops.life_files(made.scripts)
    return "\n".join(told + made.told + work.brought(plan, code))


demands.WHOLE.append(forsale.hears)
jobs.TALKS.append(shops.talks)
demands.CHECKS.append(forsale.checks)
scenes.TELLS.append(keeping.tells)
