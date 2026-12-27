"""What is another number by now, in the words of the recipe that would change it: "Dagger: 1d4 damage -> 3d100 damage". For "what have I changed so far?" and "back to how it was". Nobody keeps a journal: the tables in the
user's hak are held against those that count without it"""
import functools
from typing import NamedTuple

import recipecards
import rowwork
import thingnames
from owntables import read
from rowwork import Cell, asks_more, figure

SAID = ("levels", "low", "above", "upto", "strengths")  # which rows a recipe takes for the levels in a sentence, see rowwork.Work.rows: here there is no sentence
NEW = "new"  # in a Cell without a column: the whole row


class Change(NamedTuple):
    """What is different in a row, as far as one recipe knows it"""
    card: object       # None: no recipe knows it, and it is told as the table has it
    things: frozenset  # {(kind, its row)} of all that it is about: the fighter and the skill of a line in his list
    who: str
    what: str
    before: str
    after: str
    cells: list        # [Cell]
    seen: tuple        # ((kind, its row),) for the picture


def differences(tables):
    """{file: ({row: [Cell]} of rows that were there before, [numbers of the rows that are new])} between the user's hak and what counts without it"""
    out = {}
    for file, data in tables.changed_already().items():
        before, now = tables.before(file), read(data)
        if not before:
            out[file] = {}, [n for n, row in enumerate(now.rows) if any(cell is not None for cell in row)]
            continue
        before, rows, new = read(before), {}, []
        at = {column.lower(): k for k, column in enumerate(now.columns)}
        both = [(column, k, at[column.lower()]) for k, column in enumerate(before.columns) if column.lower() in at]
        alike = before.columns == now.columns
        for n, row in enumerate(now.rows):
            old = before.rows[n] if n < len(before.rows) else ()
            if alike and row == old:
                continue
            if not any(cell is not None for cell in old):
                new += [n] * any(cell is not None for cell in row)
            elif cells := [Cell(file.removesuffix(".2da"), n, column, old[was], row[now_]) for column, was, now_ in both if row[now_] != old[was]]:
                rows[n] = cells
        if rows or new:
            out[file] = rows, new
    return out


class Teller:
    """tables: owntables.Tables, names: thingnames.Names"""
    def __init__(self, tables, names):
        self.tables, self.names, self.work, self.known, self.olds = tables, names, rowwork.Work(tables, names), {}, {}

    def old(self, file):
        """The Table as it counts without the user's own hak, None if there is none"""
        if file not in self.olds:
            data = self.tables.before(file)
            self.olds[file] = read(data) if data else None
        return self.olds[file]

    def was_there(self, kind, n):
        """Whether the game or somebody else's hak has this feat, class or race: a line that is about a new one belongs to that"""
        old = self.old(f"{self.names.kinds[kind].table}.2da")
        return bool(old) and n < len(old.rows) and any(cell is not None for cell in old.rows[n])

    def recipes(self, file):
        """[(a recipe for this table, the rows of those whose table it is)]: the classes with this list of skills"""
        if file not in self.known:
            self.known[file] = out = []
            for card in recipecards.all_cards():
                if card.source and card.sets:
                    try:
                        table = self.tables.now(self.names.kinds[card.source].table)
                        at = table.column(card.table)
                    except ValueError:  # this game has no such table
                        continue
                    if owners := [n for n, row in enumerate(table.rows) if (row[at] or "").lower() == file.removesuffix(".2da")]:
                        out.append((card, owners))
                elif card.sets and f"{card.table}.2da" == file:
                    out.append((card, []))
        return self.known[file]

    @staticmethod
    def fits(card, row, n):
        """Whether a recipe would have taken this row, whatever the sentence said"""
        for left, right in card.rows:
            wanted = right.removeprefix("not ")
            if left == "all" or wanted in SAID or wanted in card.of:
                continue
            cell = str(n) if left == "row" else row.get(left.lower())
            if (cell is not None if wanted == "something" else cell is None if wanted == "****" else (cell or "").lower() == wanted.lower()) == right.startswith("not "):
                return False
        return True

    def whose(self, card, owners, row, n):
        """[{kind: rowwork.Row}] as if somebody had just said it. Several, if one of them only stands in the name of a column: the ability in StrAdjust"""
        out = [{}]
        for kind in card.of:
            known, by = self.names.kinds[kind], next((left for left, right in card.rows if right == kind), "")
            if kind == card.source:
                some = [self.work.row(kind, owners[0])._replace(title=asks_more([self.names.title(kind, one) for one in owners], None, 2))]
            elif by:
                number = figure(row.get(by.lower()))
                some = [self.work.row(kind, number)] if isinstance(number, int) and 0 <= number < len(self.tables.now(known.table).rows) else []
            elif known.table:
                some = [self.work.row(kind, n)] if known.table == card.table else []
            else:
                some = [self.work.row(kind, one) for one in dict.fromkeys(means for _, means in known.said if "," not in means)]
            out = [its | {kind: one} for its in out for one in some]
        return out

    def told(self, file, n, cells=()):
        """[Change] of one row. Without cells it is a new one: [] if no recipe makes such rows, or if it belongs to something new, which stays"""
        table, stem = self.tables.now(file), file.removesuffix(".2da")
        now = {column.lower(): cell for column, cell in zip(table.columns, table.rows[n])}
        was = now | {cell.column.lower(): cell.before for cell in cells}
        found, left = [], {cell.column: cell for cell in cells}
        for card, owners in self.recipes(file):
            if (not cells and not card.new) or not self.fits(card, was, n):
                continue
            for its in self.whose(card, owners, was, n):
                try:
                    mine = {column for words, _ in card.sets for column in self.work.columns(words, table, its)}
                except ValueError:  # another hak has the table without this column
                    continue
                if cells and not mine & left.keys():
                    continue
                only = self.work.only(card, table, its, n, was)
                before, after = self.work.told(card, was if cells else {}, table, its, only), self.work.told(card, now, table, its, only)
                if before == after:
                    continue  # what was changed is nothing that this recipe has words for
                exact = sum(self.work.exact(card, row, its, only) is not None for row in (was, now))
                things = frozenset([(kind, one.number) for kind, one in its.items()] + [(card.source, one) for one in owners])
                seen = ((card.of[0], its[card.of[0]].number),) if card.of and self.names.kinds[card.of[0]].table else ()
                found.append((-len(mine & left.keys()), -exact, len(found), mine, Change(card, things, self.work.who(card, its, table, n), card.title, before, after, [], seen)))
        if not cells:
            whole = found and self.old(file) and all(self.was_there(kind, one) for kind, one in found[0][-1].things if self.names.kinds[kind].table)
            return [found[0][-1]._replace(cells=[Cell(stem, n, "", None, NEW)])] if whole else []
        out = []
        for *_, mine, change in sorted(found, key=lambda one: one[:3]):
            if some := [left.pop(column) for column in [*left] if column in mine]:
                out.append(change._replace(cells=some))
        return out + [Change(None, self.itself(stem, n), self.name(table, stem, n), f"{file}, {cell.column}", cell.before or "nothing", cell.after or "nothing", [cell], tuple(self.itself(stem, n))) for cell in left.values()]

    def itself(self, stem, n):
        return frozenset((kind.name, n) for kind in self.names.kinds.values() if kind.table == stem)

    def name(self, table, stem, n):
        """What a row is called"""
        for kind, _ in self.itself(stem, n):
            if (title := self.names.title(kind, n)) != str(n):
                return title
        return next((thingnames.plain(value) for value in table.rows[n] if value and figure(value) is None), "") or f"row {n}"
