"""What somebody says about the game's own numbers, from their words to the tables: understood, worked out, told in plain words, and only then written into a hak of their own. Also "what have I changed so far?" and "arrows
back to how they were", which need no journal: the tables in the user's hak are held against those that count without it"""
import re
from typing import NamedTuple

import changedrows
import hakbox
import meanings
import recipecards
import rowwork
import thingnames
import tweaks
from hakfile import Hak
from owntables import Tables, read
from rowwork import asks_more
from tilebook import base

BACK = re.compile(r"\b(?:back (?:to|as) (?:how|what|the way) (?:it|they|all|everything|that) (?:was|were)(?: before)?|back to (?:normal|the original|what the game has|the game's own)|(?:as|like) (?:it was|they were|in the game|before)(?: again)?|"
                  r"undo(?: all(?: of (?:it|them))?| everything| my changes?)?|restore|reset|take back|normal again|the game's own again)\b")
ASKS = re.compile(r"\b(?:what (?:have|did|has|was) (?:i|we|you|been|already)?.*\bchange[ds]?|(?:which|show(?: me)?|list|tell me) (?:all |of )?(?:my|our|the) changes?|what is (?:different|changed)|my changes so far)\b")
KNOWN = re.compile(r"\b(?:what|which)\b.*\b(?:can|could) (?:i|we|you|one|be)\b.*\b(?:change[ds]?|rules?|recipes?|numbers?)\b|\bwhich recipes\b|\blist (?:of )?(?:the |all )?recipes\b")
ABOUT = re.compile(r"\b(?:rules?|tables?|game|numbers?|2das?|recipes?)\b")
VERB = r"(?:gets?|gives?|ha(?:s|ve)|can|could|do(?:es)?|should|shall|must|may|are|is|costs?|weighs?|stacks?|deals?|walks?|runs?|needs?|starts?|begins?|takes?|loses?|gains?|looks?|hits?|saves?|casts?|uses?|wears?|carry|carries|lasts?)"
NEW = re.compile(rf": |^(?:(?:make|create|add|invent|build|there (?:is|are)) )*(?:an?|another|one|my|our|some|two|three)(?: (?:new|own|other|custom))? (?:(?!{VERB}\b)[\w'-]+ ){{0,3}}?(?:spell|feat|class|race|subrace|item|sword|weapon|ring|armor|potion|monster|person)s?"
                 r"(?:$|,| (?:called|named|of|like|with|for|from|which|who|that|and)\b)|^(?:prestige )?(?:spell|feat|class|race|subrace)(?:$|,)")  # a new thing is described, and none that is there gets another number
SPELL = re.compile(r"\b(?:casters?|targets?|victims?|friends?|allies|foes)\b|\b(?:rounds?|minutes?|turns?|d\d+)(?: for (?:each|every))? (?:per |a )?level\b|,\s*(?:wizard|sorcerer|cleric|druid|bard|paladin|ranger)s? \d\b")  # "teleports the caster, wizard 4"
SOMEBODY = re.compile(rf"^(?:an?|the|my|one|some|two|three) (?:(?!{VERB}\b)[\w'-]+ ){{1,3}}?(?:who|whom|whose|that|which|called|named|with|like)\b|^(?:knows?|wears?|carries|holds?|speaks?|sells?|has|is|will)\b")  # "a wizard who knows Fireball", "knows Fireball"
BEGINS = re.compile(r"^(?:(?:the|an?|all|every|each|any|no|my|only|just|please|let|make|give|set|put|raise|lower|increase|decrease|reduce|double|halve|half|of|forbid|ban|allow|remove|change|should|shall|can|do|does|why|more|less|fewer|better) )*")
ACTS = re.compile(rf"\b(?:{VERB}|make|let|set|put|raise|lower|double|halve|half|twice|more|less|fewer|not?|nobody|everybody|only|without|ban|forbid|disable|allow|remove|new|own|(?:every|each) level|\w+er)\b|\d")  # "a shop" alone says nothing about the numbers of shops
PLUS = re.compile(rf"^(?!.*\b(?:{VERB}|make|let|by)\b)[\w' -]+ \+\d+$")  # "a ring of protection +1"
HELP = ("Nothing was changed. make_rule(\"what can I change?\") lists what can be said; study_2da explains any table, and change_2da changes a single cell of it. A new spell, feat, skill, class or race begins with its name: "
        "\"Burning Arrows: ...\".")
MANY = 6  # lines of one wish that are told, before "and so on"
ROWS = 600  # rows of one table that are looked at one by one, if all of it is asked for
STAY = "New rows stay, for things in the module may use them."


class Plan(NamedTuple):
    files: dict     # {file: bytes} for the user's hak
    dones: list     # [rowwork.Done]
    answers: list   # [tweaks.Wish] for what no table can do: their recipes say what can
    unclear: list   # [text] of the parts that nobody understood
    notes: list
    lift: bool      # the user's hak has to go above the others
    names: thingnames.Names


def lines_of(what):
    return [line for line in (part.strip(" -*•\t") for part in str(what).splitlines()) if line]


def looks(what):
    """Whether it only asks"""
    return all(ASKS.search(line.lower()) or KNOWN.search(line.lower()) for line in lines_of(what)) and bool(lines_of(what))


def at_hand(hak, haks, texts="", shown=None, last={}):  # noqa: B006  kept until a table is another
    """(the tables as they count now, the names in them, the one who reads sentences, {what was worked out with them already})"""
    tables, game = Tables(hak, haks, shown), base()
    if last.get("of") != (tables.stamp, texts) or last["game"] is not game:
        names = thingnames.Names(tables.data, texts)
        last.update(of=(tables.stamp, texts), game=game, names=names, reader=tweaks.Reader(names), plans={})
    return tables, last["names"], last["reader"], last["plans"]


def means(line, haks=(), sure=True, hak="my_things"):
    """Whether a sentence is about the game's own numbers. sure: the words could be for somebody else, too, so all of them have to be understood. Else it is enough that it says something of a thing
    there is: "druids can wear metal armor" gets an honest answer then. Never one that describes a new thing, or somebody"""
    text = tweaks.simple(line)
    if NEW.search(text) or SOMEBODY.search(text) or sure and (PLUS.search(text) or not ACTS.search(text) and not ASKS.search(text) and not KNOWN.search(text) and not BACK.search(text)):
        return False
    if ASKS.search(text) or KNOWN.search(text):
        return not sure or bool(ABOUT.search(line.lower()))
    tables, names, reader, _ = at_hand(hak, haks)
    if back := BACK.search(text):
        wishes = reader.read(BACK.sub(" ", text))
        return not sure or bool((tables.mine or tables.shown) and not any(wish.lost for wish in wishes) and (any(wish.things or wish.card and not wish.lacks for wish in wishes) or ABOUT.search(line.lower().replace(back[0], ""))))
    wishes = reader.read(text) if sure else reader.settled(text)
    whole = bool(wishes) and all(wish.card and not wish.lacks and not wish.lost for wish in wishes)
    if sure or whole or not wishes or SPELL.search(text):
        return whole
    first = BEGINS.match(text).end()
    if wishes[0].card and not wishes[0].card.bare and any(thing.words and thing.start <= first for thing in wishes[0].things.values()):
        return True
    does = re.match(rf"(?:[\w'-]+ ){{1,3}}?(?:{VERB}|better|worse|stronger|weaker)\b", text[first:])  # "a quiver costs 5 gold"
    return bool(does) and bool(wishes[0].card or any(thing.start <= first for kind in ("item", "class", "race", "skill") for thing in names.find(kind, text[:first + does.end()])))


def planned(what, hak="my_things", haks=(), texts="", shown=None):
    """Everything worked out, and nothing written. It is asked for once more when the page is drawn, and after the yes"""
    tables, names, reader, plans = at_hand(hak, haks, texts, shown)
    if (key := (str(what), tuple(tables.haks))) in plans:
        return plans[key]
    work, dones, answers, unclear, notes = rowwork.Work(tables, names), [], [], [], []
    for line in lines_of(what):
        if BACK.search(tweaks.simple(line)):
            dones += restored(line, tables, names)
            continue
        for wish in reader.settled(line):
            if not wish.card or wish.lacks and not wish.card.answers:
                unclear.append(missing(wish))
            elif wish.card.answers:
                answers.append(wish)
            else:
                dones.append(work.carry_out(wish))
                notes += [f'Read "{thing.words}" as {thing.title}.' for thing in wish.things.values() if thing.guess and thing.words]
                if wish.lost:
                    notes.append(f"""Not understood in "{wish.words}": {', '.join(f'"{word}"' for word in wish.lost)}.""")
    files = tables.changed()
    above = tables.below(files)
    if above:
        notes.append(f"{tables.hak}.hak goes above {', '.join(f'{one}.hak' for one in above)}: the highest hak with a table counts, and all of their rows are in it.")
    plans[key] = Plan(files, dones, answers, unclear, [*notes, *dict.fromkeys(tables.notes)], bool(above), names)
    return plans[key]


def missing(wish):
    """What a part of the sentence still needs, with an example"""
    if not wish.card:
        return f'"{wish.words}": no recipe fits.'
    card = wish.card
    need = [WHAT.get(kind, f"which {kind}") for kind in wish.lacks if kind != "sense"] or ["it in one short sentence of its own"]
    return f'"{wish.words}": {card.title}? Say {" and ".join(need)}, such as "{card.field("example").split(" | ")[0]}".' + (f" Not understood: {', '.join(wish.lost)}." if wish.lost else "")


WHAT = {"amount": "how much or what instead", "item": "which item", "creature": "which creature", "class": "which class", "race": "which race", "feat": "which feat", "spell": "which spell", "skill": "which skill"}


# ---- in words ------------------------------------------------------------------------------------------------------
def few(lines, most=MANY):
    """Of many lines the first, the last and some between"""
    if len(lines) <= most:
        return lines, 0
    at = sorted({round(n * (len(lines) - 1) / (most - 1)) for n in range(most)})
    return [lines[n] for n in at], len(lines) - len(at)


def lines_told(done, to="->", most=MANY):
    """["Arrow: 99 in one stack -> 500 in one stack"]"""
    new, same = [line for line in done.lines if line.before != line.after], [line for line in done.lines if line.before == line.after]
    some, left = few(new, most)
    out = [f"{line.who}: {line.before} {to} {line.after}" for line in some] + [f"... and {left} more"] * bool(left)
    if not new and same:
        out = [f"{line.who}: {line.before}. That is so already." for line in few(same)[0]]
    return out


def goes_along(card):
    """What somebody should know of such a change before they say yes"""
    return card.lines("Know")[:2] + ["That the game takes this number is only read in its tables, not tried in the game: try it before you count on it."] * (card.field("sure") == "only read")


def told(plan, again=False):
    """The answer without the last step, which only the caller knows. again: it was read before the yes, so what is good to know isn't said once more"""
    out, said, most = [], set(), 2 if len(plan.dones) > 4 and not any(done.wish for done in plan.dones) else MANY  # all of it goes back, in many tables
    for done in plan.dones:
        tables = sorted({f"{cell.table.removesuffix('.2da')}.2da" for cell in done.cells})
        out.append(f"{done.title}{f' ({asks_more(tables, None, 3)})' if tables else ''}:")
        out += [f"- {line}" for line in lines_told(done, most=most)] + [f"- {note}" for note in done.notes]
        if done.wish and done.wish.card.title not in said:
            said.add(done.wish.card.title)
            then = [line.replace("{n}", next((cell.after for cell in done.cells if cell.after), "")) for line in done.wish.card.lines("Then")[:1]]
            out += [f"  {words}: {line}" for words, some in (("Good to know", () if again else goes_along(done.wish.card)), ("To see it", done.wish.card.lines("See")[:1]), ("NEXT", then)) for line in some]
    for wish in plan.answers:
        out += [f"{wish.card.title}: {' '.join(wish.card.lines('Answer'))}", *(f"  NEXT: {line}" for line in ways(wish))]
    out += plan.notes
    if plan.unclear:
        out += ["NOT UNDERSTOOD, and nothing was done for it:", *(f"- {one}" for one in plan.unclear)]
    return out


def proved(plan, hak):
    """After it was written: the tables as they lie in the hak now, held against what was said"""
    there, faults = Hak(hakbox.hak_path(hak)), []
    for file, data in plan.files.items():
        now, meant = hakbox.Table(there[file]), hakbox.Table(data)
        faults += [f"{file} is not as planned"] * (now.rows != meant.rows or now.columns != meant.columns)
    cells = [cell for done in plan.dones for cell in done.cells]
    return f"NOT RIGHT: {'; '.join(faults)}." if faults else f"Checked in {hakbox.hak_path(hak).name}: {len(cells)} cell{'s' * (len(cells) != 1)} of {' and '.join(plan.files)} {'are' if len(cells) != 1 else 'is'} as said, and all else is as it was."


def ways(wish):
    """How to get what no table can do: those that name what was asked for, else all of them"""
    every = wish.card.lines("Then")
    return [line for line in every if named_in(line.split(":")[0], wish.words)] or every


def named_in(way, words):
    """Whether a way is about the thing that was asked for: "A portrait" of "a new portrait for players" """
    return any(thingnames.key(word) in map(thingnames.key, words.split()) for word in re.findall(r"[a-z]{4,}", way.lower()) if word not in tweaks.FILL)


def tables_told(files):
    """"baseitems.2da: Every kind of item" for whoever never saw such a table"""
    return [f"{file}: {about.split(':')[0].split('. ')[0]}." for file in files if (about := meanings.ABOUT.get(file.removesuffix(".2da")))]


# ---- what was changed, and back again ---------------------------------------------------------------------------------
def changes(hak="my_things", haks=(), texts=""):
    """What have I changed so far? -> [text]"""
    tables, names, *_ = at_hand(hak, haks, texts)
    found, teller = changedrows.differences(tables), changedrows.Teller(tables, names)
    if not found:
        return [f"{tables.hak}.hak changes nothing of the game's own numbers" + (": it has no table yet." if not tables.mine else f": its tables ({asks_more(tables.mine, None, 4)}) are as they are without it.")]
    out = [f"{tables.hak}.hak{' with what is only shown so far' if tables.shown else ''} against the game" + (" and the other haks of the module" if tables.others else "") + ":"]
    stay = False
    for file, (rows, new) in found.items():
        same, others = {}, []
        for n, cells in [*rows.items()][:ROWS]:
            for one in teller.told(file, n, cells):
                same.setdefault((one.what, one.before, one.after), []).append(one.who)
        for n in new:
            for one in (told := teller.told(file, n)):
                same.setdefault((one.what, one.before, one.after), []).append(one.who)
            others += [n] * (not told)
        some, left = few([*same.items()])
        out += [f"- {what}: {asks_more(who, None, 4)}: {before} -> {after}" for (what, before, after), who in some] + [f"  ... and {left} more in {file}"] * bool(left)
        out += [f"  ... and {len(rows) - ROWS} more rows of {file}"] * (len(rows) > ROWS)
        if others:
            stay = True
            out.append(f"- {file}: {len(others)} new row{'s' * (len(others) > 1)}, from {others[0]} on: {asks_more([teller.name(tables.now(file), file.removesuffix('.2da'), n) for n in others], None, 4)}")
    return [*out, f'"back to how it was" takes the numbers back, all of them or those of one thing: "arrows back to how they were".{f" {STAY}" * stay}']


def restored(line, tables, names):
    """Back to how it was: everything, or what the sentence names -> [Done], one for each table"""
    rest = BACK.sub(" ", tweaks.simple(line)).strip(" ,.")
    found, teller, things, cards, out = changedrows.differences(tables), changedrows.Teller(tables, names), {}, [], []
    every = not [word for word in re.findall(r"[a-z]{2,}", rest) if word not in tweaks.FILL and word != "everything"]  # "everything" is also the word for all items, as in "make everything cheaper"
    told = {file: ([one for n, cells in [*rows.items()][:ROWS if every else None] for one in teller.told(file, n, cells)], {n: teller.told(file, n) for n in new}) for file, (rows, new) in found.items()}
    if not every:
        for kind in {kind for changed, new in told.values() for one in [*changed, *(one for some in new.values() for one in some)] for kind, _ in one.things}:
            if some := {n for thing in names.find(kind, rest) for n in thing.rows}:
                things[kind] = some
        cards = [card for card in recipecards.all_cards() if card.table and not card.bare and any(pattern.search(rest) for pattern in card.say)]
        if not things and not cards:
            raise ValueError(f'"{rest}": nothing of that name was changed in {tables.hak}.hak. "What have I changed so far?" tells what was. Nothing was done.')
    columns = {(card.table, column.lower()) for card in cards for words, _ in card.sets for column in words.split()}
    named = lambda one: [any(kind == its and n in some for its, n in one.things) for kind, some in things.items() if any(kind == its for its, _ in one.things)]  # "the charisma of elves": both have to fit
    meant = lambda one: (not things or bool(fits := named(one)) and all(fits)) and (not cards or one.card in cards or any((cell.table, cell.column.lower()) in columns for cell in one.cells))
    for file, (changed, new) in told.items():
        table, rows = tables.now(file), found[file][0]
        some = [one for one in changed if meant(one)]
        lists = {n: one for n, those in new.items() for one in those if meant(one)}
        cells = [cell for one in some for cell in one.cells] if not every else [cell for those in rows.values() for cell in those]
        for cell in cells:
            table.rows[cell.row][table.column(cell.column)] = cell.before
        for n in lists:  # a line in the list of a class or race: nothing in a module goes by its number
            table.rows[n] = [None] * len(table.columns)
        while lists and len(table.rows) > len(teller.old(file).rows) and not any(cell is not None for cell in table.rows[-1]):
            table.rows.pop()
        notes = [f"... and {len(rows) - ROWS} more rows of {file}"] * (every and len(rows) > ROWS)
        if every and (stay := [n for n in new if n not in lists]):
            notes.append(f"{asks_more([teller.name(table, file.removesuffix('.2da'), n) for n in stay], None, 4)}: {STAY[0].lower()}{STAY[1:]}")
        if cells or lists or notes:
            lines = [rowwork.Line(one.who, one.after, f"{one.before}, as it was", one.seen) for one in [*some, *lists.values()]]
            turned = [cell._replace(before=cell.after, after=cell.before) for cell in [*cells, *(cell for one in lists.values() for cell in one.cells)]]
            out.append(rowwork.Done(None, "Back to how it was", rowwork.gathered(lines), turned, notes))
    if not any(done.cells for done in out):
        raise ValueError(f"{tables.hak}.hak has changed nothing of that, so there is nothing to take back. Nothing was done.")
    return out


def known():
    """What can I change? -> [text]: the recipes with an example of each, as few words as possible"""
    out = {}
    for card in recipecards.all_cards():
        out.setdefault(card.file.replace("_", " "), []).append(card.field("example").split(" | ")[0])
    return ["Say it in plain words, several at once if you like. These are examples, one for each recipe:", *(f"- {file}: " + "; ".join(f'"{one}"' for one in some) for file, some in out.items())]
