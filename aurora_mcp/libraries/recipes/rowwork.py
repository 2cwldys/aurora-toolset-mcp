"""Carries out what a recipe says, in the tables and nowhere else: finds the rows, works out each cell from the one before, keeps within the bounds, and says it in plain words: "Arrow: 99 in one stack -> 500 in one stack".
No row is ever taken out and none changes its number, for everything in a module counts them"""
import functools
import itertools
import re
from typing import NamedTuple

import amounts
import hakbox
import recipecards
import spellbooks
import thingnames
import tweaks
from amounts import Amount
from owntables import read
from thingnames import Thing, plain

DICE = (2, 3, 4, 6, 8, 10, 12, 20)
NEVER = 0xFFFFFFFF


class Cell(NamedTuple):
    table: str
    row: int
    column: str
    before: str | None
    after: str | None


class Line(NamedTuple):
    who: str     # "Arrow"
    before: str  # "99 in one stack"
    after: str
    things: tuple = ()  # ((kind, its row),) of whom it is about, for their pictures


class Done(NamedTuple):
    wish: object
    title: str
    lines: list
    cells: list
    notes: list


class Row(NamedTuple):
    """One row of a kind that a recipe speaks of"""
    number: object
    cells: dict
    title: str


def figure(cell):
    """The number in a cell: 99, 0.1, 1.5f, 0x0F, or None"""
    if cell is None:
        return None
    if re.fullmatch(r"0x[0-9a-fA-F]+", cell):
        return int(cell, 16)
    return amounts.plain(float(cell.rstrip("fF"))) if re.fullmatch(r"-?(?:\d+\.?\d*|\.\d+)[fF]?", cell) else None


def written(n, old):
    """A number as the cell had it before: 3.0f -> 1.5f, 2.00 -> 5.0"""
    return f"{n}{'.0' if '.' in (old or '') and '.' not in str(n) else ''}{'f' if re.fullmatch(r'-?[0-9.]+f', old or '') else ''}"


def said(n):
    """A number as people read it"""
    return f"{n:,}" if isinstance(n, (int, float)) and abs(n) >= 10000 else f"{n:g}" if isinstance(n, float) else str(n)


def asks_more(names, one, more=3):
    names = [*dict.fromkeys(names)]
    return ("; " if any(", " in name for name in names) else ", ").join(names[:more]) + (f" and {len(names) - more} more" if len(names) > more else "")


class Work:
    """tables: owntables.Tables, names: thingnames.Names"""
    def __init__(self, tables, names):
        self.tables, self.names, self.near = tables, names, []

    # ---- which rows, which columns -----------------------------------------------------------------------
    def row(self, kind, number):
        kind_ = self.names.kinds[kind]
        if not kind_.table:
            return Row(number, {}, next((said[0] for said, means in kind_.said if means == number), str(number)))
        table = self.tables.now(kind_.table)
        return Row(number, {name.lower(): cell for name, cell in zip(table.columns, table.rows[number])}, self.names.title(kind, number))

    def rows(self, conditions, table, its, wish, own):
        """The numbers of the rows that a recipe means. its: {kind: Row}, own: the row of the first of them, if the table is its own"""
        if not conditions:
            return [own]
        picked = [n for n, row in enumerate(table.rows) if any(cell is not None for cell in row)]
        for left, right in conditions:
            if left == "all":
                continue
            negated, right = right.startswith("not "), right.removeprefix("not ")
            at = None if left == "row" else table.column(left)
            if right in ("levels", "low", "above", "upto", "strengths"):
                level = wish.amount if hasattr(wish.amount, "low") else wish.levels
                top = level.low - 1 if level and re.search(r"\b(?:beyond|above|past|higher|after)\b", level.words) else level.high if level else None  # "nobody gets beyond level 20"
                low, high = (level.low, level.high) if right == "levels" and level else (level.low, level.low) if right == "low" and level else (top + 1, 10 ** 6) if right == "above" and level else (1, top) if right == "upto" and level else (None, None)
                if right == "strengths" and (hit := tweaks.STRONG.search(wish.words)):
                    low = high = int(hit[1] or hit[2])
                keep = lambda n, value: low is None or value is not None and low <= value <= high
                picked = [n for n in picked if keep(n, n if at is None else figure(table.rows[n][at]))]
                continue
            wanted = str(its[right].number) if right in its else right
            fits = lambda cell: cell is not None if wanted == "something" else cell is None if wanted == "****" else (cell or "").lower() == wanted.lower()
            picked = [n for n in picked if fits(str(n) if at is None else table.rows[n][at]) != negated]
        return picked

    def first(self, kind, thing):
        """Of a feat in several steps, such as Sneak Attack, only the first. One that there is for each weapon has to be named"""
        titles = [self.names.title(kind, n) for n in thing.rows]
        if len(titles) > 1 and (inside := [hit[1] for one in titles if (hit := re.search(r"\(([^)]*)\)$", one))]) and not any(re.search(r"\d", one) for one in inside):
            raise ValueError(f"{thing.title} is there {len(titles)} times, each for another one: say which, such as {thing.title} {inside[0]} or {thing.title} {inside[-1]}. Nothing was changed.")
        return thing.rows[:1]

    @staticmethod
    def level_of(wish):
        return wish.amount.low if hasattr(wish.amount, "low") else wish.amount.n if isinstance(wish.amount, Amount) else wish.levels.low if wish.levels else 0

    def filled(self, words, its):
        """"{ability}Adjust", "MIN{ABILITY}", "SPELL_{class.Label}" with what they stand for"""
        def one(hit):
            kind, _, column = hit[1].partition(".")
            row = its[kind.lower()]
            value = str(row.cells.get(column.lower()) or "") if column else str(row.number)
            return value.upper() if kind.isupper() else value
        return re.sub(r"\{([\w.]+)\}", one, words)

    def columns(self, words, table, its):
        """The columns of a set line. "C*" are all that begin so, "ReqFeat#" those with a number behind"""
        out = []
        for name in self.filled(words, its).split():
            if "*" in name or "#" in name:
                pattern = re.compile(re.escape(name).replace(r"\*", r".*").replace(r"\#", r"\d+"), re.I)
                out += [column for column in table.columns if pattern.fullmatch(column)]
            elif name:
                out.append(table.columns[table.column(name)])
        return out

    # ---- a value there and back --------------------------------------------------------------------------
    def back(self, worth, cell, row):
        """What people would call this cell: 1 in TenthLBS is 0.1 pounds"""
        n = figure(cell)
        if n is None or not worth.by:
            return cell if n is None else n
        by = figure(worth.factor) if figure(worth.factor) is not None else figure(row.get(worth.factor.lower()))
        by = 1 if not by else by
        return amounts.plain(n / by if worth.by == "*" else n * by)

    def there(self, worth, n, row, old, whole):
        """The cell for a number that people said"""
        if not isinstance(n, (int, float)):
            return n
        by = figure(worth.factor) if worth.factor and figure(worth.factor) is not None else figure(row.get(worth.factor.lower())) if worth.factor else None
        value = n * by if worth.by == "*" and by else n / by if worth.by == "/" and by else n
        if whole and value != int(value):
            value = max(int(value + 0.5), 1) if value > 0 else -int(-value + 0.5)
        if isinstance(old, str) and old.lower().startswith("0x"):
            return f"0x{int(value):X}"
        return written(amounts.plain(value), old)

    @staticmethod
    def whole(table, column, old):
        """Whether a cell takes whole numbers only: as far as the table shows it. One with a fraction among hundreds proves nothing"""
        at = table.column(column)
        cells = [cell for row in table.rows if (cell := row[at]) is not None and figure(cell) is not None]
        return "." not in (old or "") and sum("." in cell for cell in cells) * 10 < max(1, len(cells))

    # ---- one wish ----------------------------------------------------------------------------------------
    def carry_out(self, wish):
        """-> Done. Nothing is changed if something of it can't be"""
        card, lines, cells, notes, self.near = wish.card, [], [], [], []
        rows = [self.first(kind, wish.things[kind]) if kind == card.field("first") else wish.things[kind].rows for kind in card.of]
        other = self.row(card.of[0], wish.amount.rows[0]) if card.takes == "like" and isinstance(wish.amount, Thing) else None
        for picked in itertools.product(*rows):
            its = {kind: self.row(kind, number) for kind, number in zip(card.of, picked)}
            name = its[card.source].cells.get(card.table.lower()) if card.source else card.table
            if not name:
                notes.append((its[card.source].title, "no change, there is no such table for it"))
                continue
            table = self.tables.now(name)
            if card.source:
                self.shared(card, its, wish, name, notes)
            own = next((row.number for kind, row in its.items() if self.names.kinds[kind].table == card.table), its[card.of[0]].number) if card.of and not card.source else None
            found, new = self.rows(card.rows, table, its, wish, own), False
            if not found and card.new and not (isinstance(wish.amount, tuple) and wish.amount[:2] == ("name", "no")):
                found, new = [self.fresh(table, card, its, wish)], True
                cells.append(Cell(name.lower(), found[0], "", None, "new"))
            if not found:
                notes.append((self.who(card, its, table, None), card.field("none") or "there is no such row, so nothing changes"))
            for n in found:
                self.one(wish, card.sets, name, table, n, its, other, lines, cells, notes, main=True, fresh=new)
            for also in card.also:
                beside = self.tables.now(self.filled(also.table, its))
                for n in self.rows(tuple((left, self.filled(right, its)) for left, right in also.rows), beside, its, wish, own):
                    self.one(wish, also.sets, self.filled(also.table, its), beside, n, its, other, lines, cells, notes, main=False)
        self.rises(card, cells)
        return Done(wish, card.title, gathered(lines), [cell for cell in cells if cell.before != cell.after], together(notes, self.near))

    def rises(self, card, cells):
        """A table in which each level needs more than the one before has to stay one. "COLUMN lifts": the next ones go up with it"""
        if card.field("rising"):
            column, _, lifts = card.field("rising").partition(" ")
            table = self.tables.now(card.table)
            at, before = table.column(column), None
            for n, row in enumerate(table.rows):
                now = figure(row[at])
                if lifts and now is not None and before is not None and now < before[1]:
                    cells.append(Cell(card.table, n, column, row[at], table.rows[before[0]][at]))
                    row[at], now = table.rows[before[0]][at], before[1]
                if now is not None and before is not None and now < before[1]:
                    raise ValueError(f"Then row {n} of {card.table}.2da would have {said(now)}, less than the {said(before[1])} of the one before, and each level has to need more. Say it for all levels from there on. Nothing was changed.")
                before = before if now is None else (n, now)

    def shared(self, card, its, wish, name, notes):
        """Other classes may use the same table: then it changes for them, too"""
        kind = self.names.kinds[card.source]
        table = self.tables.now(kind.table)
        at, mine = table.column(card.table), {*wish.things[card.source].rows}
        also = [self.names.title(card.source, n) for n, row in enumerate(table.rows) if n not in mine and (row[at] or "").lower() == name.lower()]
        if also:
            notes.append(f"{asks_more(also, 'more')} {'goes' if len(also) == 1 else 'go'} by the same table ({name.lower()}), so it is so for them, too.")

    def fresh(self, table, card, its, wish):
        """A new line in a list, such as a skill that a class didn't know yet"""
        n = hakbox.new_row(table)
        table.rows[n] = [None] * len(table.columns)
        for columns, worth in card.new:
            value = worth.slot if worth.fixed else self.known(worth.slot, its)
            for column in self.columns(columns, table, its):
                if value is not None:
                    table.rows[n][table.column(column)] = str(value).replace('"', "'") if value != "****" else None
        return n

    @staticmethod
    def known(slot, its):
        kind, _, column = slot.partition(".")
        return None if kind not in its else its[kind].cells.get(column.lower()) if column else str(its[kind].number)

    def one(self, wish, sets, name, table, n, its, other, lines, cells, notes, main, fresh=False):
        """The cells of one row"""
        card, row = wish.card, {column.lower(): cell for column, cell in zip(table.columns, table.rows[n])}
        todo = self.fresh_cells = {}
        who, self.name = self.who(card, its, table, n), name
        for columns, worth in sets:
            its_columns = self.columns(columns, table, its)
            if not its_columns:
                notes.append(f"{name} has no column {columns}")
            listed = "#" in columns
            if listed:
                new = self.of_list([row.get(column.lower()) for column in its_columns], wish.amount, card)
                todo |= dict(zip(its_columns, new))
                continue
            for k, column in enumerate(its_columns):
                old = row.get(column.lower())
                if worth.filled and old is None:
                    continue
                if worth.fixed:
                    todo[column] = None if worth.slot == "****" else worth.slot
                    continue
                try:
                    value = self.value(card, worth, wish, its, other, old, row, k if len(columns.split()) > 1 else 0, table, column, who, n)
                except LookupError as none:
                    notes.append((who, none.args[0]))
                    continue
                todo[column] = value
        for column, value in todo.items():
            before = row.get(column.lower())
            if value != before and not (figure(value) is not None and figure(value) == figure(before)):
                table.rows[n][table.column(column)] = value
                cells.append(Cell(name.lower().removesuffix(".2da"), n, column, before, value))
        if main:
            now = {column.lower(): cell for column, cell in zip(table.columns, table.rows[n])}
            only = self.only(card, table, its, n, row)
            lines.append(Line(who, self.told(card, {} if fresh else row, table, its, only), self.told(card, now, table, its, only), ((card.of[0], its[card.of[0]].number),) if card.of and self.names.kinds[card.of[0]].table else ()))

    def of_list(self, olds, amount, card):
        """The cells of ReqFeat0 to ReqFeat4: these feats and no others, or one of them not any more"""
        kept = [old for old in olds if old is not None]
        if isinstance(amount, Thing):
            new = [str(n) for n in amount.rows]
            kept = [old for old in kept if old not in new] if amount.guess else new
        else:
            kept = [value for value in str(card.names.get(amount[1], "****")).split() if value != "****"]
        return (kept + [None] * len(olds))[:len(olds)]

    def fixed(self, words, its, n, old, worth):
        """A value that stands in the recipe: 3, ****, "spell.Innate" of the row that was named, "@cls_savthr_fight.FortSave" of the same row in another table"""
        if words == "****":
            return None
        if words.startswith("@"):
            table, _, column = words[1:].partition(".")
            table = self.tables.now(table)
            return table.rows[n][table.column(column)] if n < len(table.rows) else old
        if words.split(".")[0] in its and "." in words:
            return self.known(words, its)
        return words if figure(words) is None or words.startswith("0x") else written(figure(words), old) if "." not in words else words

    def value(self, card, worth, wish, its, other, old, row, part, table, column, who, n):
        amount, slot = wish.amount, re.split(r"[. ]", worth.slot)[0]
        if slot == "like" and other:
            return other.cells.get(worth.slot.partition(".")[2].lower())
        if slot == "along":  # by as much as the first one, from what there is
            lead = next(self.columns(columns, table, its)[0] for columns, one in card.sets if not one.fixed and one.slot != "along")
            was, now, mine = figure(row.get(lead.lower())), figure(table.rows[n][table.column(lead)]) if lead not in self.fresh_cells else figure(self.fresh_cells[lead]), figure(old)
            return old if None in (was, now, mine) or not was else self.there(worth._replace(by="", factor=""), amounts.plain(mine * now / was), row, old, self.whole(table, column, old))
        if slot == "has":  # 1 if the row has something there, such as a feat that is used
            return "1" if self.known(worth.slot.split()[1], its) is not None else "0"
        if slot == "another":  # what another row of the list has: no list has a gap in it
            at = table.column(column)
            return next((other[at] for other in table.rows if other[at] is not None and other[at] != old), old)
        if slot == "game":  # as it was before
            before = self.tables.before(self.name)
            before = read(before) if before else table
            return before.rows[n][before.column(column)] if n < len(before.rows) and column.lower() in map(str.lower, before.columns) else old
        if slot == "circle":
            circle, late = spellbooks.circle(self.tables, column, self.level_of(wish))
            if not late:
                self.near.append(f"{who}: no spell comes so late in that class, so it has the last there is now")
            return str(circle)
        if slot in its:
            return self.known(worth.slot, its)
        if slot in ("low", "levels", "last"):
            level = wish.amount if hasattr(wish.amount, "low") else wish.levels
            if isinstance(amount, tuple) and amount[0] == "name" and amount[1] in card.names and not level:
                return self.fixed(card.names[amount[1]], its, n, old, worth)
            return str((level.high if slot == "last" else level.low) if level else self.level_of(wish))
        if isinstance(amount, Thing):
            return str(amount.rows[0])
        if hasattr(amount, "low"):
            return self.there(worth, amount.low, row, old, True)
        if not isinstance(amount, Amount):
            fixed = card.names.get(amount[1], "****").split()
            return self.fixed(fixed[part] if part < len(fixed) else fixed[-1], its, n, old, worth)
        whole = self.whole(table, column, old)
        if card.takes in ("one of", "like"):
            return self.next_of(card, amount, old, who)
        if slot in ("wide", "high"):
            return str(amount.n[slot == "high"])
        n = self.back(worth, old, row)
        if slot in ("count", "die") and card.takes == "dice":
            return self.rolled(amount, slot, row, card, who)
        if card.takes == "die" and amount.how == "step":
            at = min(range(len(DICE)), key=lambda k: abs(DICE[k] - (n or 0))) + (1 if amount.n > 0 else -1)
            return str(DICE[max(0, min(len(DICE) - 1, at))])
        if amount.how != "set" and not isinstance(n, (int, float)):
            if n is None and ("nothing" in card.names or (card.low or 0) <= 0) and amount.how == "plus":
                n = 0
            else:
                raise LookupError("no change, it has no such number")
        new = amounts.changed(n, amount, *card.step) if amount.how != "set" else amount.n
        if n == -1 and "unlimited" in card.names and amount.how != "set":
            raise LookupError("no change, it has no limit")
        if card.low is not None and not card.low <= new <= card.high:
            if amount.how == "step" or amount.how == "times" and new < card.low:
                new = max(card.low, min(card.high, new))
            else:
                raise ValueError(f"{who}: {said(new)} doesn't work. {card.title}: {said(amounts.plain(card.low))} to {said(amounts.plain(card.high))}" + (f" ({card.field('bounds')})" if card.field("bounds") else "") + ". Nothing was changed.")
        cell = self.there(worth, new, row, old, whole)
        if (got := self.back(worth, cell, row)) != new and isinstance(got, (int, float)):
            if got == n:
                raise LookupError("no change, the table takes whole numbers only, and that is too little for one")
            if amount.how == "set":
                self.near.append(f"{who}: exactly {said(new)} isn't possible, the table takes whole numbers only. {said(got)} comes nearest.")
        return cell

    @staticmethod
    def next_of(card, amount, old, who):
        """One step along the words of a recipe: slow, normal, fast"""
        values = [*dict.fromkeys(card.names.values())]
        at = next((n for n, value in enumerate(values) if value.lower() == (old or "****").lower()), None)
        if at is None:
            raise LookupError("no change, it is none of these now: say which one it shall be")
        new = at + round(amount.n) if abs(amount.n) >= 1 else at + (1 if amount.n > 0 else -1)
        if not 0 <= new < len(values):
            raise LookupError(f"no change, it is {'the most' if new > 0 else 'the least'} there is already")
        return None if values[new] == "****" else values[new]

    def rolled(self, amount, slot, row, card, who):
        """2d6 of a weapon"""
        count, die = (figure(row.get(column.lower())) for column, worth in card.sets if worth.slot in ("count", "die"))
        if amount.how == "dice":
            if not (1 <= amount.n[0] <= 100 and 2 <= amount.n[1] <= 100):
                raise ValueError(f"{who}: {amount.n[0]}d{amount.n[1]} doesn't work. {card.title}: 1 to 100 dice with 2 to 100 sides. Nothing was changed.")
            return str(amount.n[slot == "die"])
        if not count or not die:
            raise LookupError("no change, it does no damage of its own")
        if amount.how == "times":
            new = count * amount.n, die
            if new[0] != int(new[0]) or not new[0]:
                new = count, max(2, int(die * amount.n))
        elif amount.how == "step":
            at = min(range(len(DICE)), key=lambda k: abs(DICE[k] - die)) + (1 if amount.n > 0 else -1)
            new = count, DICE[max(0, min(len(DICE) - 1, at))]
        else:
            raise ValueError(f"{who}: the table has only dice, no {amount.n:+d} on top. Say which dice, such as 1d10. Nothing was changed.")
        return str(int(new[slot == "die"]))

    # ---- in words ------------------------------------------------------------------------------------------
    def who(self, card, its, table, n):
        if card.field("called"):
            return self.words(card.field("called"), its, table, n)
        return ": ".join(dict.fromkeys(row.title[:1].upper() + row.title[1:] if k == 0 else row.title for k, row in enumerate(its.values()) if row.title)) if its else card.title

    def words(self, text, its, table, n):
        row = {column.lower(): cell for column, cell in zip(table.columns, table.rows[n])} if n is not None else {}

        def one(hit):
            name, _, column = hit[1].partition(".")
            if name in its:
                return str(its[name].cells.get(column.lower()) or "") if column else its[name].title
            return "nothing" if name.lower() in row and row[name.lower()] is None else str(row.get(name.lower(), n if name == "row" else hit[0]))
        return re.sub(r"\{([\w.]+)\}", one, text)

    def only(self, card, table, its, n, row):
        """The columns that tell of a row: of the many in a table of experience the one for a monster of the same strength"""
        shown = card.field("show") and self.filled(card.field("show"), its | {"level": Row(row.get("level") or n, {}, "")})
        if shown and shown.lower() in map(str.lower, table.columns):
            return [shown]
        return self.columns(next((columns for columns, worth in card.sets if not worth.fixed), card.sets[0][0]), table, its)

    @staticmethod
    def raw(row, only):
        cells = [row.get(column.lower()) for column in only]
        return cells, " ".join(cell or "****" for cell in cells) or "****"

    def exact(self, card, row, its, only):
        """What a recipe says of just this value, such as "weighs nothing", or None"""
        cells, raw = self.raw(row, only)
        for value, words in card.told:
            value = self.filled(value, its) if value and "{" in value else value
            if value is not None and (raw.lower() == value.lower() or value == "****" and not any(cells) or figure(raw) is not None and figure(raw) == figure(value)):
                return words
        return None

    def told(self, card, row, table, its, only):
        """A row in the words of the recipe"""
        if (words := self.exact(card, row, its, only)) is not None:
            return self.words(words, its, table, None)
        cells, raw = self.raw(row, only)
        words = next((words for value, words in card.told if value is None), "{n}")
        slots = {"books": spellbooks.told(self.tables, row, self.plurals)} if "{books}" in words else {}
        for columns, worth in card.sets:
            for column in self.columns(columns, table, its)[:1] if not worth.fixed else ():
                slots.setdefault(worth.slot, self.back(worth, row.get(column.lower()), row))
        listed = [cell for cell in cells if cell is not None]
        if "{feats}" in words:
            slots["feats"] = " and ".join(self.names.title("feat", int(cell)) for cell in listed if cell.isdigit())
        if "{plus}" in words:
            slots["plus"] = f"{'+' if (slots.get('n') or 0) > 0 else ''}{said(slots.get('n'))}"
        slots["n"] = self.named(card, raw, listed, slots.get("n"), only, row)
        return self.words(re.sub(r"\{(\w+)\}", lambda hit: str(said(slots[hit[1]]) if hit[1] in slots and slots[hit[1]] is not None else "nothing" if hit[1] in slots else hit[0]), words), its, table, None)

    @functools.cached_property
    def plurals(self):
        """{label of a class: "wizards"}"""
        classes = self.tables.now("classes")
        label, plural = classes.column("Label"), classes.column("Plural") if "plural" in map(str.lower, classes.columns) else None
        return {row[label]: (thingnames.text_of(row[plural]) if plural is not None else "").lower() or f"{thingnames.plain(row[label])}s".lower() for row in classes.rows if row[label]}

    def named(self, card, raw, listed, n, only, row):
        """What {n} is: a number, one of the words of the recipe, or the names of the rows it speaks of"""
        if card.takes not in ("number", "times", "die", "level") and (name := next((name for name, value in card.names.items() if name not in recipecards.SPECIAL and value.lower() == raw.lower()), None)):
            return name
        kind = card.takes if card.takes in self.names.kinds else card.of[0] if card.takes == "like" else ""
        if kind and self.names.kinds[kind].table and card.takes != "like":
            return " or ".join(self.names.title(kind, int(cell)) for cell in listed if cell.isdigit()) or "nothing"
        if card.field("show") and only:
            by = next((worth for columns, worth in card.sets if only[0].lower() in columns.lower().split() and not worth.fixed), None)
            return figure(row.get(only[0].lower())) if by is None else self.back(by, row.get(only[0].lower()), row)
        return n if n is not None else raw


def together(notes, more):
    """Notes that say the same of several things are one"""
    out, same = [], {}
    for one in notes:
        if isinstance(one, tuple):
            if one[1] not in same:
                same[one[1]] = []
                out.append(one)
            same[one[1]].append(one[0])
        else:
            out.append(one)
    return list(dict.fromkeys([*(f"{asks_more(same[one[1]], '', 4)}: {one[1]}." if isinstance(one, tuple) else one for one in out), *more]))


def gathered(lines):
    """Rows with the same change are one line: "Goblin, Goblin Chieftain and 4 more" """
    out, kinds = {}, thingnames.kinds()
    for line in lines:
        out.setdefault((line.before, line.after), []).append(line)
    whose = lambda some: [thingnames.LETTER.sub("", one.who) if len(some) > 1 and one.things and kinds[one.things[0][0]].loose else one.who for one in some]  # "Goblin, Shaman A" and "B" are two looks of one
    return [some[0]._replace(who=asks_more(whose(some), "", 4), things=tuple(dict.fromkeys(thing for one in some for thing in one.things))) for some in out.values()]
