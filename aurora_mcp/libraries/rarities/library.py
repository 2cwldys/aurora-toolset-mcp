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
    "the rarity Legendary is gold, one in 200, from level 12", "which rarities are there?"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    if asks({"what": what}):
        return "\n".join(listed(work.drv.check.files(), haks, what))
    plan = work.plan()  # which saves what the user has open
    files = plan.drv.check.files()
    titles = {code: str(work.shown_name(code) or code) for code in (name[:-4] for name in files if name.endswith(".git"))}
    if "module.ifo" not in files:
        raise ValueError("Open or make a module first: the rarities stand in its variables. Nothing was made.")
    made = finds.Bench(files, haks, random.Random(f"{what} {area} {sorted(name for name in files if name.endswith('.uti'))}"), plan.ways)
    if new := ranked(made, what):
        return "\n".join([*new, *brought(work, plan, files, made, "")])
    if name := rareasked.stranger(what, made.tiers, made.wares, {one.lower().removeprefix("the ") for one in (*(ware.name for ware in made.own), *titles.values())}):
        there = [ware.name for ware in made.own if finds.RARITY in variables_of(load_gff(files[f"{ware.code}.uti"])[0])]
        raise ValueError(f"Nothing in this module is called {name!r}. {'Its finds: ' + ', '.join(there[:12]) + (f' and {len(there) - 12} more' if len(there) > 12 else '') if there else 'It has no finds yet'}. Nothing was made or changed.")
    told, sales, show = [], [], ""
    for order in rareasked.read(what, made.tiers, made.wares, made.own, titles.values()):
        lines, codes, those = carried_out(order, made, areas_of(order, area, titles, made.files), titles, what)
        told += lines
        show = show or (codes[0] if codes else "")
        sales += [(order.shop, codes[0] if codes else "", [one.name for one in those])] if order.shop else []
    told += brought(work, plan, files, made, show)
    told += [sold(who, code or home_of(who, files) or next(iter(titles), ""), titles, names) for who, code, names in sales]
    return "\n".join(told)


def ranked(made, what):
    """What a sentence about the rarities themselves changes -> what is told of it, or [] if it is about finds"""
    changes, lost, many = [], [], 0
    for one in tiers.meant(made.tiers, what):
        if tiers.ABOUT.search(one) and (change := tiers.changed(made.tiers, one)):
            changes.append(one)
            many = max(many, made.renamed(*change))
        else:
            lost.append(one)
    if not changes:
        return []
    return ["The rarities of this module now:", *tiers.listed(made.tiers), *([f"{many} {'finds that are there have' if many > 1 else 'find that is there has'} gone along: color, line in the story and what a script reads."] if many else []),
            *(f"{one} and {other} have the same color now, so nobody can tell them apart by their names: \"the rarity {other} is gold\" changes that." for one, other, _ in tiers.alike(made.tiers)), *([f"Not used: {', '.join(map(repr, lost))}."] if lost else [])]


def carried_out(order, made, codes, titles, what):
    """Does what one clause says -> (what is told, the areas, [Find])"""
    told, those, same = [], [], []
    if order.ends:
        for code in codes:
            many = made.out_of_chests(code)
            told.append(f"{many or 'None'} of the chests in {titles[code]} {'hand' if many else 'handed'} out finds {'no more' if many else 'before'}.")
        return [*told, "The finds themselves are still there."], codes, []
    made.never, made.dark = order.never, order.dark
    level, why = level_for(order, codes[0] if codes else "", made.files, made)
    near = f"{'the ' * bool(re.search(rf'(?i)\bthe {re.escape(titles[codes[0]])}', what))}{titles[codes[0]]}" if order.boxes else ""
    names = {ware.name.lower() for ware in made.own}
    if order.every:
        those = tagged(made, level)
        if not those:
            return ["No item of the module is without a rarity, or there is none yet that players wear or fight with. Nothing was changed."], codes, []
        told.append(f"{len(those)} item{'s' * (len(those) > 1)} got their rarity by what they are worth beside the dearest find for level {level}, {made.yard.dearest(level):,} gold.")
    for one, want in order.marks:
        there = [*made.ours()]
        waits = {its for code in codes for its in made.waiting(load_gff(made.files[f"{code}.git"])[0])} if one == rareasked.HERE else ()
        for its in [its for its in there if its in waits] or (there if one in (rareasked.ALL, rareasked.HERE) else [one]):
            if want == Want() and (not order.level or order.boxes or order.shop or order.wants):
                same.append(made.found(its, load_gff(made.files[f"{its}.uti"])[0]))
            else:
                was = made.found(its, load_gff(made.files[f"{its}.uti"])[0])
                those.append(made.retold(its, want, want.tier, order.level))
                if want.step and those[-1].tier == was.tier:
                    order = order._replace(notes=(*order.notes, f"{was.name} is {was.tier.name} already, and no rarity here is {'better' if want.step > 0 else 'plainer'}. A {'higher' if want.step > 0 else 'lower'} level does it: \"{was.name} for level {max(1, min(yardstick.HIGHEST, was.level + 2 * want.step))}\"."))
    if order.marks:
        made.sorted()
    for want in order.wants:
        rarities = [want.tier] * want.many if want.tier is not None else made.by_chance(want.many, want.level or level)
        those += [made.make(want if not n else want._replace(name="", seen="", told=""), tier, want.level or level, near) for n, tier in enumerate(rarities)]
    if not those and not same:
        if any(one in (rareasked.ALL, rareasked.HERE) for one, _ in order.marks):
            raise ValueError("The module has no finds yet. Say which ones to make: \"the chests in the Old Crypt hand out three rare finds\". Nothing was changed.")
        if any(", for " in one for one in order.lost):
            raise ValueError(f"{'; '.join(order.lost)}. Nothing was made or changed.")
        example = '"the rarity Legendary is gold, one in 200, from level 12", "add a rarity Mythic: red", "the rarities are Worn, Fine and Storied"' if tiers.ABOUT.search(what) else EXAMPLE
        raise ValueError(f"It isn't clear what shall be made{f': {order.lost[0]!r} says nothing here' if order.lost else ''}. Say it like {example}. Nothing was made.")
    told += [f"{why}"] if why and (order.wants or order.every) else []
    told += [line for one in those for line in as_told(one, len(those), what)]
    told += [f"There are two things called {one.name} now. \"{one.name}: called ...\" gives one of them another name." for one, want in zip(those[-len(order.wants):], order.wants) if want.name and want.name.lower() in names]
    if same:
        told.append(f"Of what is there already: {listing([one.name for one in same])}.")
    those += same
    if order.boxes:
        for code in codes:
            told.append(lies(made.into_chests(code, [one.code for one in those], order.chance, order.again, order.boxes, order.single), titles[code], len(those)))
        told += ["Each find comes only once, in whichever of these areas somebody opens the right chest first."] * (len(codes) > 1)
        made.files |= finds.script_files()
    told += order.notes
    if order.lost:
        told.append(f"Not used: {', '.join(repr(one) for one in order.lost)}. {SAY_IT}" if order.wants else f"Not used: {', '.join(repr(one) for one in order.lost)}.")
    if order.past and those:
        told.append(f"The stories are ours, and say nothing of {' and '.join(repr(one) for one in order.past)}. Write one that does: make_finds(what=\"{those[-1].name}: story: ...\").")
    if order.wants and not order.boxes and not order.shop:
        told.append(f"They are in the palette, and nobody finds them yet. \"The chests in {titles[codes[0]] if codes else next(iter(titles.values()), 'the crypt')} hand out the finds\" does it, or \"Hilda sells {those[0].name}\", or lay one there: "
                    f"place(area, [{{\"what\": \"{those[0].name}\", \"x\": 10, \"y\": 15}}]).")
    return told, codes, those


def lies(put, title, many):
    """What is told of chests that hand out finds"""
    again = f"comes again {put.again // 60 or 1} minutes after somebody opened it" if put.again else "comes only once"
    other = f"No {put.instead} there can be opened by players, so something else was taken. " if put.instead else ""
    if put.own:
        return f"{other}{'One chest' if put.many == 1 else f'{put.many} chests'} in {title} ({put.names}) hold{'s' * (put.many == 1)} {'it' if many == 1 else 'them'}{f' in {put.chance} of 100 cases' if put.chance < 100 else ' for certain'}, besides what {'it holds' if put.many == 1 else 'they hold'} anyway. {'It' if many == 1 else 'Each'} {again}."
    return (f"{other}{put.many} of the things that players can open in {title} ({put.names}) hold one of them{f' now and then: in {put.chance} of 100 cases' if put.chance < 100 else ' as long as any are left'}, besides what they hold anyway, and a rarer one less often. Whoever opens all of them finds about {min(many, put.many * put.chance / 100):.2g} of them. "
            f"{f'With those that were there already {put.waiting} finds wait there now, and what was said here goes for all of them. ' * (put.waiting > many and not put.own)}Each find comes only once{', and once more after all were found' if put.again else ''}. \"One in ten\", \"every chest\" and \"again after 30 minutes\" change that.")


def sold(who, code, titles, names):
    """The shop gets them, too. What is wrong with it doesn't undo the finds"""
    call = {"area": titles.get(code, code), "what": f"{who} also sells {listing(names)}"}
    try:
        return bench.then("make_shop", **call)
    except (ValueError, KeyError) as err:
        return f"The finds are there, but nobody sells them yet: {str(err).removeprefix('ValueError: ').rstrip('.')}. Then make_shop(area={call['area']!r}, what={call['what']!r})."


def home_of(who, files):
    """The area in which somebody of that name stands"""
    said = {word for word in re.findall(r"\w{3,}", who.lower()) if word not in ("the", "shop")}
    return next((name[:-4] for name in sorted(files) if name.endswith(".git") for one in load_gff(files[name])[0].get("Creature List") or () if said and said <= {*re.findall(r"\w{3,}", creatures.called(one).lower())}), "")


def listing(names):
    return " and ".join(filter(None, (", ".join(names[:-1]), names[-1])))


def as_told(one, many, what=""):
    """What the agent hears about a find, and tells the user. what: the user's words"""
    entry = one.fields
    said = lambda field: " ".join(tiers.colortext.plain(yardstick.store.spoken(entry.get(field)) or "").split())
    story = said("DescIdentified").removesuffix(one.tier.name).strip()
    dear = f", more than the {one.most:,} that are usual for it" if one.worth > one.most else ""
    words = {rareasked.exactly(hit[0])[0][0]: hit[0].strip() for hit in rareasked.gifts.EXACT.finditer(what)}
    called = lambda theme: rareasked.gifts.CALLED[theme.key]
    missing = [*(called(theme) for theme, known in one.less if not known), *(repr(words.get(it, f"+{it[2]}")) for it in one.cannot)]
    return [f"- {one.name} ({one.code}): {one.what}, {one.tier.name}, level {one.level}, worth {one.worth:,} gold{dear}. {'; '.join(one.can) or 'It has no magic'}.",
            *([f"  Not on it: {listing(missing)}. Such a thing can't have that."] if missing else []), *(f"  Known for {called(theme)} would be {known}, for which its level and rarity leave no room." for theme, known in one.less if known), *([f"  +{one.plus} is the most there is, so it has that."] if one.plus else []),
            f"  Before it is identified: {said('Description')}" if many <= 3 else f"  Its story: {story[:150].rsplit(' ', 1)[0]} ...", *([f"  Its story: {story}"] if many <= 3 else [])]


def listed(files, haks, what=""):
    made = finds.Bench(files, haks, random.Random(0))
    own = [made.found(code, fields) for code, fields in made.ours().items()]
    tier = rareasked.tier_in(what, made.tiers)[0]
    some = [one for one in own if one.name.lower() in what.lower()] or ([one for one in own if one.tier == made.tiers[tier]] if tier is not None and rareasked.re.search(rf"\b{rareasked.FINDS}\b", what, re.I) else own)  # "list all legendary items"
    where = {}
    for name, data in files.items():
        if name.endswith(".git") and finds.LIST.encode() in data:
            for code in made.waiting(load_gff(data)[0]):
                where.setdefault(code, []).append(name[:-4])
    lines = [f"- {one.name} ({one.code}): {one.what}, {one.tier.name}, level {one.level}, worth {one.worth:,} gold" + (f", in the chests of {', '.join(where[one.code])}" if one.code in where else "") for one in sorted(some, key=lambda one: -one.fields["Cost"])]
    return ["The rarities of this module:" if any(name.startswith(tiers.NAME) for name in variables_of(load_gff(files["module.ifo"])[0]) if "module.ifo" in files) else "The usual rarities, as long as nobody changes them:", *tiers.listed(made.tiers),
            f"{len(own) or 'No'} {'find is' if len(own) == 1 else 'finds are'} in the module{':' if some else '.'}" + (f" Of these {len(some) or 'none'} {'is' if len(some) == 1 else 'are'} meant:" if len(some) != len(own) else ""), *lines[:40], *([f"... and {len(lines) - 40} more"] if len(lines) > 40 else [])]


def chested(files):
    """The areas with something in them that players can open"""
    return [name[:-4] for name in sorted(files) if name.endswith(".git") and any(yardstick.opened(one) for one in load_gff(files[name])[0].get("Placeable List") or ())]


def areas_of(order, area, titles, files):
    """The codes of the areas that an order is about"""
    if order.places == (rareasked.EVERY_AREA,) or order.ends and not order.place and not area:
        those = [name[:-4] for name in sorted(files) if name.endswith(".git") and finds.LIST.encode() in files[name]] if order.ends else chested(files)
        if not those:
            raise ValueError("No chest hands out finds. Nothing was changed." if order.ends else "No area has a chest that players can open. Put some there first: furnish(area, \"three chests\"). Nothing was made.")
        return those
    if order.places:
        return [area_of(one, titles) for one in order.places]
    try:
        code = area_of(order.place or area, titles)
    except ValueError:  # "the chests in the crypt", and which crypt that is stands in area
        if not area or not order.place:
            raise
        code = area_of(area, titles)
    if not code and order.boxes and len(those := chested(files)) == 1:
        code = those[0]
    if order.boxes and not code:
        raise ValueError(f"Say in which area these chests stand: {', '.join(titles.values()) or 'there is none yet'}. Nothing was made.")
    return [code] if code and (order.boxes or order.place or area) else []


def area_of(words, titles):
    """The code of an area by its title, a part of it that no other one has, or its file name. Of a single one nobody has to say the name"""
    plain = lambda text: re.sub(r"[^\w ]", "", text.lower()).removeprefix("the ").strip()
    said = plain(words)
    hits = [code for code, title in titles.items() if said and said in (code.lower(), plain(title))] or [code for code, title in titles.items() if said and {*said.split()} <= {*plain(title).split()}]
    if said and len(hits) != 1:
        raise ValueError(f"{'Several areas are' if hits else 'No area is'} called {words!r}. There are: {', '.join(titles.values()) or 'none yet'}. Nothing was made.")
    return hits[0] if hits else next(iter(titles)) if len(titles) == 1 else ""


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
