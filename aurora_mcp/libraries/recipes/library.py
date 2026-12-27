"""The game's own numbers in plain words: "arrows stack to 500", "wizards have a d6", "half of the experience up to level 10". What can be said stands in recipebook/, one small file of text for each kind of change, and
recipebook/README.md tells how to write another. There is no tool: make_rule of the library rules asks this one for what is no new spell, feat, class or race"""
import changepage
import content
import demands
import gamechanges
import hakbox
import lookup
import numbers_asked
import recipecards
import rules
from shelf import Library, bench

here = Library(
    __file__, "1.0", "the game's own numbers in plain words, such as how many arrows stack or what a longsword costs: ask make_rule", needs=("rules",),
    words=r"\b(?:stacks? (?:to|of|up|size)|(?:arrows?|bolts?|bullets?|potions?|scrolls?|gems?|kits?) stack|weighs? (?:nothing|less|more|\d)|(?:the )?game'?s (?:own )?(?:rules?|numbers?|tables?)|house ?rules?|2das?|experience penalty|"
          r"skill points|hit di(?:e|ce)|level cap|(?:fighter|wizard|rogue|monk|cleric|druid|bard|ranger|paladin|sorcerer|barbarian)s (?:get|have|walk|run|can))\b",
    tries=[("in my game arrows shall stack to 500", {"arrows stack to 500": lambda old, new: bool(new.haks) and stacks(new.haks, "WAmAr") == "500"})])


def stacks(haks, kind):
    """How many of an item lie in one stack, in a module with these haks"""
    table = hakbox.read_table("baseitems", haks)[0]
    return next((row[table.column("Stacking")] for row in table.rows if (row[table.column("ItemClass")] or "").lower() == kind.lower()), "")


def made(what, hak):
    """rules.Asked.made"""
    if gamechanges.looks(what):
        return "\n".join(answered(what, hak))
    plan, trying = gamechanges.planned(what, hak, bench.module_haks(), bench.module_tlk()), bench.trying()
    if not plan.dones and not plan.answers:
        raise ValueError("\n".join([*gamechanges.told(plan), gamechanges.HELP]))
    if plan.files and trying is None and not (bench.open_now() and bench.open_now().module.exists()):
        raise ValueError("Such numbers count in the module whose hak has them: open_module first. preview needs none. Nothing was changed.")
    text = gamechanges.told(plan, trying is None and bench.seen_first())
    if plan.files:
        stem = hakbox.hak_path(hak).stem
        text[:0] = bench.said_first([stem]) if trying is None else []
        if said := bench.brought_in(hak, plan.files, meanwhile=(lambda module: content.put_on_top(module, stem)) if plan.lift else None):
            text.append(said)
        numbers_asked.note(plan)
        if trying is None:
            text.append(gamechanges.proved(plan, hak))
    return "\n".join(text)


def seen(what, hak):
    """rules.Asked.sees"""
    if gamechanges.looks(what):
        lines = answered(what, hak)
        title = "What is changed so far" if any(gamechanges.ASKS.search(line.lower()) for line in gamechanges.lines_of(what)) else "What can be said"
        return changepage.listed(title, what, lines), title, lines
    plan = gamechanges.planned(what, hak, bench.module_haks(), bench.module_tlk())
    if not plan.dones and not plan.answers:
        raise ValueError("\n".join([*gamechanges.told(plan), gamechanges.HELP]))
    return changepage.page(plan, what), changepage.title_of(plan), gamechanges.told(plan)


def answered(what, hak):
    """What was changed so far, or what there is to change"""
    return [line for one in gamechanges.lines_of(what) for line in (gamechanges.changes(hak, bench.module_haks(), bench.module_tlk()) if gamechanges.ASKS.search(one.lower()) else gamechanges.known())]


def finds(haks, data):
    """lookup.FINDS: every recipe, by its own words"""
    return [lookup.Find(f"recipe {card.title}", f'make_rule("{card.field("example").split(" | ")[0]}")', f"""{card.title}: {'; '.join(f'"{one}"' for one in card.field("example").split(" | ")[:3])}. {' '.join(card.lines("Know") or card.lines("Answer"))}""",
                        " ".join([card.file.replace("_", " "), card.table, card.field("say")])) for card in recipecards.all_cards()]


rules.ASKED.append(rules.Asked(gamechanges.means, made, seen, gamechanges.looks))
lookup.FINDS.append(lookup.Steady(finds, lambda haks, data: [recipecards.BOOK]))  # the same until somebody changes a card
demands.WHOLE.append(numbers_asked.hears)
demands.CHECKS.append(numbers_asked.checks)
