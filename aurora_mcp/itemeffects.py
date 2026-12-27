"""The effects of an item by the names that the toolset shows for them, without its window: "Damage Bonus > Cold" with the value "1d6 Damage". What there is, and which kind of item can have it, stands in the game's
tables, or in those of the module's haks.

    book = Effects(item, reckoning.Book(haks))
    book.add("Damage Bonus > Cold", "1d6 Damage")    changes the item, or a ValueError says what there is
    book.remove("Damage Bonus")
    book.told()                                      ["Damage Bonus : Cold [1d6 Damage]"], as in the toolset
    book.changed(add, remove)                        all that a tool was asked for at once

A property that was made here (library weapons) means nothing to the game. prop_parts.2da says which of the game's effects belong to it, and they come and go with it.

Engine."""
from collections import Counter

from nwn import gff
from nwn.gff import Byte, Word

import fieldbook
from levels import number_in
from palette import text_of

NONE = 255             # of a second choice, where an effect has none
OF_SPELLS = "iprp_spells"
MOST = 120             # names in one answer
PARTS = "prop_parts"   # what own properties bring along: Property, Choice and Strength (none: any), and what it Gives, About what, how Much, and one thing More


def names_in(rows, column="Name"):
    """{number of the row: how the toolset calls it} of those that have a name there: the others are only for treasure that comes by chance"""
    return {n: name for n, row in enumerate(rows) if str(row.get(column)).isdigit() and (name := text_of(int(row[column])))}


def the_same(one):
    """What makes an effect of an item the one it is"""
    return tuple(int(one[field]) for field in ("PropertyName", "Subtype", "CostValue", "Param1Value"))


class Effects:
    def __init__(self, item, book):
        self.item, self.book = item, book
        base = book.row("baseitems", int(item.get("BaseItem", -1)))
        self.column, self.spells = number_in(base, "PropColumn", -1), {8: "PotionUse", 10: "WandUse"}.get(number_in(base, "PropColumn", -1), "GeneralUse")

    def about(self, n):
        return self.book.row("itempropdef", n)

    def offered(self):
        """{number: name} of the effects that this kind of item can have"""
        rows = self.book.rows("itemprops")
        mine = next((name for name in (rows[0] if rows else ()) if name.partition("_")[0] == str(self.column)), None)
        return {n: name for n, name in names_in(self.book.rows("itempropdef")).items() if mine and n < len(rows) and rows[n].get(mine) == "1"}

    def kinds(self, n):
        """{number: name} of what an effect is about, such as cold. {} if it asks for nothing"""
        table = str(self.about(n).get("SubTypeResRef") or "").lower()
        rows = self.book.rows(table)
        return {one: name for one, name in names_in(rows).items() if table != OF_SPELLS or rows[one].get(self.spells) != "0"} if table else {}

    def values(self, n):
        """{number: name} of how strong an effect can be"""
        table = self.book.row("iprp_costtable", number_in(self.about(n), "CostTableResRef")).get("Name")
        return names_in(self.book.rows(table)) if number_in(self.about(n), "CostTableResRef") and table else {}

    def second(self, n, kind):
        """-> (number of the second choice that some effects have, {number: name}). It may belong to what the effect is about"""
        table = self.book.row(str(self.about(n).get("SubTypeResRef") or ""), kind)
        at = number_in(table, "Param1ResRef", number_in(self.about(n), "Param1ResRef", NONE))
        return at, names_in(self.book.rows(self.book.row("iprp_paramtable", at).get("TableResRef"))) if at != NONE else {}

    def shown(self, one):
        """An effect as the toolset lists it: "Damage Bonus : Cold [1d6 Damage]" """
        n, kind = int(one["PropertyName"]), int(one["Subtype"])
        more = [self.kinds(n).get(kind)] if self.about(n).get("SubTypeResRef") else []
        value, extra = self.values(n).get(int(one["CostValue"])), self.second(n, kind)[1].get(int(one["Param1Value"]))
        return " : ".join(filter(None, [names_in(self.book.rows("itempropdef")).get(n, f"Effect {n}"), *more])) + "".join(f" [{part}]" for part in (value, extra) if part)

    def entry(self, n, kind=0, value=0, extra=None):
        """How an effect stands in the blueprint"""
        at = self.second(n, kind)[0]
        return gff.Struct(0, PropertyName=Word(n), Subtype=Word(kind), CostTable=Byte(number_in(self.about(n), "CostTableResRef")), CostValue=Word(value),
                          Param1=Byte(at), Param1Value=Byte(extra or 0), ChanceAppear=Byte(100))

    def brings(self, one):
        """What belongs to a property of our own, as entries of the blueprint"""
        its = {"Property": int(one["PropertyName"]), "Choice": int(one["Subtype"]), "Strength": int(one["CostValue"])}
        return [self.entry(*(number_in(row, column) for column in ("Gives", "About", "Much", "More"))) for row in self.book.rows(PARTS)
                if number_in(row, "Property", NONE) == its["Property"] and all(row.get(column) is None or number_in(row, column) == its[column] for column in ("Choice", "Strength"))]

    def wish(self, one):
        """An effect as a tool asks for it: {"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}"""
        n, kind = int(one["PropertyName"]), int(one["Subtype"])
        about = [self.kinds(n).get(kind, str(kind))] if self.about(n).get("SubTypeResRef") else []
        value, extra = self.values(n).get(int(one["CostValue"])), self.second(n, kind)[1].get(int(one["Param1Value"]))
        return {"effect": " > ".join([names_in(self.book.rows("itempropdef")).get(n, str(n)), *about]), **({"value": value} if value else {}), **({"extra": extra} if extra else {})}

    def whole(self, add=(), remove=()):
        """-> (add, remove) with all that comes and goes with a property of our own. For the toolset's window, which adds the one row that it is told and knows nothing of the others. The item stays as it is, and what
        isn't understood here goes on as it was said: the window says what is wrong with it"""
        its, more, less = Effects({**self.item, "PropertiesList": gff.List(self.item.get("PropertiesList", ()))}, self.book), [*add], [*remove]
        for name in remove:
            before = its.told()
            try:
                its.remove(name)
            except ValueError:
                continue
            gone = list((Counter(before) - Counter(its.told())).elements())
            gone.remove(next((row for row in gone if row.lower() == name.lower()), None) or next(row for row in gone if row.lower().startswith(name.lower())))
            less += gone
        asked = {str(one["effect"]).replace(" ", "").lower() for one in add}
        for one in add:
            there = len(its.item["PropertiesList"])
            try:
                its.add(one["effect"], one.get("value") or "", one.get("extra") or "")
            except ValueError:
                continue
            more += [wish for new in its.item["PropertiesList"][there + 1:] if (wish := its.wish(new))["effect"].replace(" ", "").lower() not in asked]
        return more, less

    def told(self):
        return [self.shown(one) for one in self.item.get("PropertiesList", ())]

    def changed(self, add=(), remove=()):
        """Takes some away and gives it others, [{"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}] -> what it can do now"""
        for name in remove:
            self.remove(name)
        for one in add:
            self.add(one["effect"], one.get("value") or "", one.get("extra") or "")
        return self.told()

    def remove(self, name):
        rows = self.told()
        hits = [n for n, row in enumerate(rows) if row.lower() == name.lower()] or [n for n, row in enumerate(rows) if row.lower().startswith(name.lower())]
        if len(hits) != 1:
            raise ValueError(f"{len(hits)} effects are called {name!r}. Nothing was changed. It has: {'; '.join(rows) or 'none'}")
        gone = self.item["PropertiesList"][hits[0]]
        with_it = [the_same(one) for one in self.brings(gone)]
        self.item["PropertiesList"] = gff.List([one for n, one in enumerate(self.item["PropertiesList"]) if n != hits[0] and the_same(one) not in with_it])

    def add(self, effect, value="", extra=""):
        path, every = [part.strip() for part in str(effect).split(">")], self.offered()
        n = next((n for n, name in every.items() if name.lower() == path[0].lower()), None)
        if n is None or len(path) > 2:
            raise ValueError(f"No effect {' > '.join(path[:1] if n is None else path)} for this kind of item. Nothing was changed. There are: {'; '.join(sorted(every.values())[:MOST])}")
        kinds, kind = self.kinds(n), 0
        if len(path) > 1:
            kind = next((one for one, name in kinds.items() if name.lower() == path[1].lower()), None)
        if kind is None or len(path) == 1 and kinds:
            raise ValueError((f"No effect {' > '.join(path)} for this kind of item. Nothing was changed. There are: " if kind is None else f"{path[0]} needs one of these after it: ")
                             + "; ".join(sorted(kinds.values())[:MOST]) + (". Nothing was changed." if kind == 0 else ""))
        those, (at, others) = self.values(n), self.second(n, kind)
        new = self.entry(n, kind, min(those, default=0), min(others, default=0))
        if any((int(one["PropertyName"]), int(one["Subtype"])) == (n, kind) for one in self.item.get("PropertiesList", ())):
            raise ValueError(f"{' > '.join(path)} was not added, for it has that already: {'; '.join(self.told())}. Nothing was changed. remove_effects takes it away first.")
        for wish, rows, field in ((value, those, "CostValue"), (extra, others, "Param1Value")):
            if wish:
                try:
                    new[field] = type(new[field])(fieldbook.pick(wish, [(number, [name]) for number, name in rows.items()], "value", numbers=False))
                except ValueError as err:
                    raise ValueError(f"{self.shown(new)}: {err}. Nothing was changed.") from None
        there = [(int(one["PropertyName"]), int(one["Subtype"])) for one in self.item.get("PropertiesList", ())]
        self.item["PropertiesList"] = gff.List([*self.item.get("PropertiesList", ()), new, *(one for one in self.brings(new) if (int(one["PropertyName"]), int(one["Subtype"])) not in there)])
