"""Rare finds: what this library brings along. rareasked.py reads the words, tiers.py keeps the rarities of the module, finds.py makes a find with the magic of gifts.py and the names and stories of legends.py. What a chest does with
them does one script, scripts/au_rare.nss."""
import random
import re

import creatures
import demands
import finds
import goods
import module_check
import rareasked
import scenes
import tiers
import yardstick
from finds import Want
from module_check import load_gff, variables_of
from shelf import Library, bench

EXAMPLE = '"five rare finds for level 8", "a legendary longsword called Winterbrand, of frost, for level 12", "the chests in the Old Crypt hand out three rare finds"'

SAY_IT = "A certain property or color gets on it afterwards with edit_blueprint, and guide(\"rarities\") tells what magic can be about."

here = Library(__file__, "1.0", "rare finds with a name, a story and magic that fits their level, and the rarities of a server",
               words=r"\b(?:rare|rarit(?:y|ies)|legendary|epic|mythic(?:al)?|unique|remarkable|artifacts?|relics?)\b",
               parts=[["rare finds", r"\b(?:rare|unique|legendary|epic)\s+(?:finds?|items?|treasures?|loot)\b", "make_finds(the user's words about them)"]],
               needs=("levels", "shops"),
               tries=[("three rare finds for level 8", {
                   "three finds are there": lambda old, new: len([1 for name, data in new.files.items() if name.endswith(".uti") and finds.RARITY.encode() in data]) >= 3})])


def asks(given):
    what = given.get("what") or ""
    return bool(tiers.ASKS.search(what)) and not tiers.LISTED.search(what)


@here.tool(whole=True, takes=rareasked.takes, doing="Makes rare finds", looks=asks)
def make_finds(what: str, area: str = "") -> str:
    """Rare finds in the user's words. Each gets a remarkable name, a story, magic that fits its level, and its rarity as color, line and variable: "five rare finds for level 8", "a legendary longsword called
    Winterbrand, against fire, for level 12", "the chests in the Old Crypt hand out three rare finds", "Hilda sells an epic ring". Own words: story: "...", before it is identified: "...". Then "Winterbrand is epic",
    "the rarity Legendary is purple, one in 200, from level 12", "which rarities are there?"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    if asks({"what": what}):
        return "\n".join(listed(work.drv.check.files(), haks))
    plan = work.plan()  # which saves what the user has open
    files = plan.drv.check.files()
    titles = {code: str(work.shown_name(code) or code) for code in (name[:-4] for name in files if name.endswith(".git"))}
    if "module.ifo" not in files:
        raise ValueError("Open or make a module first: the rarities stand in its variables. Nothing was made.")
    made = finds.Bench(files, haks, random.Random(f"{what} {area} {sorted(name for name in files if name.endswith('.uti'))}"), plan.ways)
    if tiers.ABOUT.search(what) and (change := tiers.changed(made.tiers, what)):
        new, names = change
        many = made.renamed(new, names)
        return "\n".join(["The rarities of this module now:", *tiers.listed(new), *([f"{many} {'finds that are there have' if many > 1 else 'find that is there has'} gone along: color, line in the story and what a script reads."] if many else []), *brought(work, plan, files, made, "")])
    order = rareasked.read(what, made.tiers, made.wares, made.own, titles.values())
    code = area_of(area or order.place, titles)
    if order.boxes and not code:
        raise ValueError(f"Say in which area these chests stand: {', '.join(titles.values()) or 'there is none yet'}. Nothing was made.")
    if order.ends:
        many = made.out_of_chests(code)
        return "\n".join([f"{many or 'None'} of the chests in {titles[code]} {'hand' if many else 'handed'} out finds {'no more' if many else 'before'}. The finds themselves are still there.", *brought(work, plan, files, made, code)])
    level, why = level_for(order, code, files, made)
    lies = f"{'the ' * bool(re.search(rf'(?i)\bthe {re.escape(titles[code])}', what))}{titles[code]}" if order.boxes else ""
    told, those, same = [], [], []
    if order.every:
        those = tagged(made, level)
        if not those:
            return "No item of the module is without a rarity, or there is none yet that players wear or fight with. Nothing was changed."
        told.append(f"{len(those)} item{'s' * (len(those) > 1)} got their rarity by what they are worth beside the dearest find for level {level}, {made.yard.dearest(level):,} gold.")
    for one, want in order.marks:
        there = [*made.ours()]
        here_ = [its for its in made.listed_in(load_gff(files[f"{code}.git"])[0]) if its in there] if code and one == rareasked.HERE else []
        for its in here_ or (there if one in (rareasked.ALL, rareasked.HERE) else [one]):
            if want == Want():
                same.append(made.found(its, load_gff(made.files[f"{its}.uti"])[0]))
            else:
                those.append(made.retold(its, want, want.tier, order.level))
    if order.marks:
        made.sorted()
    for want in order.wants:
        rarities = [want.tier] * want.many if want.tier is not None else made.by_chance(want.many, level)
        those += [made.make(want if not n else want._replace(name="", seen="", told=""), tier, level, lies) for n, tier in enumerate(rarities)]
    if not those and not same:
        if any(one in (rareasked.ALL, rareasked.HERE) for one, _ in order.marks):
            raise ValueError("The module has no finds yet. Say which ones to make: \"the chests in the Old Crypt hand out three rare finds\". Nothing was changed.")
        raise ValueError(f"It isn't clear what shall be made{f': {order.lost[0]!r} says nothing here' if order.lost else ''}. Say it like {EXAMPLE}. Nothing was made.")
    told += [f"{why}"] if why and (order.wants or order.every) else []
    told += [line for one in those for line in as_told(one, len(those))]
    if same:
        told.append(f"Of what is there already: {listing([one.name for one in same])}.")
    those += same
    if order.boxes:
        many, names, chance = made.into_chests(code, [one.code for one in those], order.chance, order.again, order.boxes)
        told.append(f"{many} of the things that players can open in {titles[code]} ({names}) hold one of them now and then: in {chance} of 100 cases, besides what they hold anyway, and a rarer one less often. Each find comes only once"
                    f"{', and once more after all were found' if order.again else ''}. \"One in ten\", \"every chest\" and \"again after 30 minutes\" change that.")
        made.files |= finds.script_files()
    told += order.notes
    if order.lost:
        told.append(f"Not used: {', '.join(repr(one) for one in order.lost)}. {SAY_IT}" if order.wants else f"Not used: {', '.join(repr(one) for one in order.lost)}.")
    if order.past and those:
        told.append(f"The stories are ours, and say nothing of {' and '.join(repr(one) for one in order.past)}. Write one that does: make_finds(what=\"{those[-1].name}: story: ...\").")
    told += brought(work, plan, files, made, code if order.boxes else "")
    if order.shop:
        told.append(sold(order.shop, code or home_of(order.shop, files) or next(iter(titles), ""), titles, [one.name for one in those]))
    elif not order.boxes and order.wants:
        told.append(f"They are in the palette, and nobody finds them yet. \"The chests in {next(iter(titles.values()), 'the crypt')} hand out the finds\" does it, or \"Hilda sells {those[0].name}\", or lay one there: "
                    f"place(area, [{{\"what\": \"{those[0].name}\", \"x\": 10, \"y\": 15}}]).")
    return "\n".join(told)


def sold(who, code, titles, names):
    """The shop gets them, too. What is wrong with it doesn't undo the finds"""
    call = {"area": titles.get(code, code), "what": f"{who} also sells {listing(names)}"}
    try:
        return bench.then("make_shop", **call)
    except (ValueError, KeyError) as err:
        return f"The finds are there, but nobody sells them yet: {err}. Then make_shop(area={call['area']!r}, what={call['what']!r})."


def home_of(who, files):
    """The area in which somebody of that name stands"""
    said = {word for word in re.findall(r"\w{3,}", who.lower()) if word not in ("the", "shop")}
    return next((name[:-4] for name in sorted(files) if name.endswith(".git") for one in load_gff(files[name])[0].get("Creature List") or () if said and said <= {*re.findall(r"\w{3,}", creatures.called(one).lower())}), "")


def listing(names):
    return " and ".join(filter(None, (", ".join(names[:-1]), names[-1])))


def as_told(one, many):
    """What the agent hears about a find, and tells the user"""
    entry = one.fields
    said = lambda field: " ".join(tiers.colortext.plain(yardstick.store.spoken(entry.get(field)) or "").split())
    story = said("DescIdentified").removesuffix(one.tier.name).strip()
    dear = f", more than the {one.most:,} that are usual for it" if one.worth > one.most else ""
    return [f"- {one.name} ({one.code}): {one.what}, {one.tier.name}, level {one.level}, worth {one.worth:,} gold{dear}. {'; '.join(one.can) or 'It has no magic'}.",
            f"  Before it is identified: {said('Description')}" if many <= 3 else f"  Its story: {story[:150].rsplit(' ', 1)[0]} ...", *([f"  Its story: {story}"] if many <= 3 else [])]


def listed(files, haks):
    made = finds.Bench(files, haks, random.Random(0))
    own = [made.found(code, fields) for code, fields in made.ours().items()]
    where = {}
    for name, data in files.items():
        if name.endswith(".git") and finds.LIST.encode() in data:
            for code in made.listed_in(load_gff(data)[0]):
                where.setdefault(code, []).append(name[:-4])
    lines = [f"- {one.name} ({one.code}): {one.what}, {one.tier.name}, level {one.level}, worth {one.worth:,} gold" + (f", in the chests of {', '.join(where[one.code])}" if one.code in where else "") for one in sorted(own, key=lambda one: -one.fields["Cost"])]
    return ["The rarities of this module:" if any(name.startswith(tiers.NAME) for name in variables_of(load_gff(files["module.ifo"])[0]) if "module.ifo" in files) else "The usual rarities, as long as nobody changes them:", *tiers.listed(made.tiers),
            f"{len(own) or 'No'} {'find is' if len(own) == 1 else 'finds are'} in the module{':' if own else '.'}", *lines[:40], *([f"... and {len(lines) - 40} more"] if len(lines) > 40 else [])]


def area_of(words, titles):
    """The code of an area by its title or its file name. Of a single one nobody has to say the name"""
    said = words.lower().removeprefix("the ").strip()
    hit = next((code for code, title in titles.items() if said and said in (code.lower(), title.lower().removeprefix("the "))), "")
    if said and not hit:
        raise ValueError(f"No area is called {words!r}. There are: {', '.join(titles.values()) or 'none yet'}. Nothing was made.")
    return hit or (next(iter(titles)) if len(titles) == 1 else "")


def level_for(order, code, files, made):
    """-> (the level, what is to be said about it if nobody has named one)"""
    if order.level:
        return max(1, min(yardstick.HIGHEST, order.level)), ""
    root = load_gff(files[f"{code}.git"])[0] if code else {}
    if level := int(variables_of(root).get(yardstick.OURS) or 0) or code and yardstick.level_there(root, files, yard=made.yard) or 0:
        return level, f"Nobody said for which level, so they are for level {level}, as the area is."
    return 5, "Nobody said for which level, so they are for level 5. \"For level 12\" makes others."


def tagged(made, level):
    """Every item of the module that has no rarity yet gets the one that its worth says -> [Find]"""
    out = []
    for ware in made.own:
        fields = load_gff(made.files[f"{ware.code}.uti"])[0]
        if finds.RARITY in variables_of(fields) or not made.forge.kind(ware.kind):
            continue
        part = 100 * ware.price / (made.yard.dearest(level) or 1)
        tier = next((n for n, tier in enumerate(made.tiers) if part <= tier.share), len(made.tiers) - 1)
        module_check.with_variables(fields, {yardstick.OURS: level})
        made.mark(fields, tier)
        made.files[f"{ware.code}.uti"] = module_check.packed(fields, b"UTI ")
        out.append(made.found(ware.code, fields))
    return out


def brought(work, plan, before, made, show):
    """All that is new or another now goes into the module, and the rarities into its variables, so that whoever has the server can change them there"""
    changed = {name: data for name, data in made.files.items() if before.get(name) != data}
    info = changed.pop("module.ifo", None)
    if info is None and changed:
        root, kind = load_gff(before["module.ifo"])
        info = module_check.packed(root, kind) if tiers.into_module(root, made.tiers) else None
    plan.drv.check.kept |= changed
    told = work.brought(plan, show) if changed else []
    if info is not None:
        work.while_closed({"module.ifo": info})
    return told


demands.WHOLE.append(rareasked.hears)
demands.CHECKS.insert(0, rareasked.checks)  # before those who look for loot in a chest: a chest that draws a find is empty until somebody opens it
scenes.TELLS.append(finds.tells)
module_check.CHAINS.append({finds.SCRIPT: finds.NEXT})
