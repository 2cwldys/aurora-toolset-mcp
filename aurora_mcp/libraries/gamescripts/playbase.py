"""The databases of a module while its scripts are played without the game: Sql... asks a real one, which lies in memory only and begins empty. So a bank keeps its gold, a stone knows who touched it, and a ship its owner.

A script may be a stranger's. It can write into these tables and nowhere else: no file is opened, nothing is loaded, a question that never ends is broken off, and no table grows without an end."""
import re
import sqlite3

FEW, STEPS, LONGEST, PAGES = 24, 3_000_000, 1_000_000, 4096  # databases, steps of sqlite for one question, letters in one value, pages of 4 KB for one database
NOBODY = 1  # OBJECT_INVALID, see machine.py
THING = "a thing of this game: "
AWAY = {sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH, sqlite3.SQLITE_PRAGMA}  # what leads out of it, or takes the limits off


class Given(dict):
    """What was bound. The rest is NULL, as in the game"""
    def __missing__(self, name):
        return None


class Question:
    """An sqlquery"""
    def __init__(self, base, called, sql, wrong=""):
        self.base, self.called, self.sql, self.wrong, self.given, self.rows, self.row = base, called, sql, wrong, Given(), None, None


def opened():
    base, left = sqlite3.connect(":memory:", isolation_level=None), [0]
    base.execute(f"PRAGMA max_page_count={PAGES}")
    base.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, LONGEST)
    base.set_authorizer(lambda what, first, second, *_: sqlite3.SQLITE_DENY if what in AWAY or what == sqlite3.SQLITE_FUNCTION and second == "load_extension" else sqlite3.SQLITE_OK)
    base.set_progress_handler(lambda: left.__setitem__(0, left[0] + 1) or left[0] * 1000 > STEPS, 1000)
    return base, left


def number(value, kind=int):
    """As sqlite reads a value as a number: what stands at its beginning"""
    hit = re.match(r"\s*[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?", str(value), re.I)
    return kind(float(hit[0])) if hit else kind(0)


class Databases:
    """For a World: what the functions of the game do whose name begins with Sql"""
    def opens(self, key, called, sql):
        bases = self.__dict__.setdefault("bases", {})
        if key not in bases and len(bases) >= FEW:
            return self.wrong(Question(None, called, sql), "too many databases are open here")
        if key not in bases:
            bases[key] = opened()
        asked = Question(bases[key], called, sql)
        self.tried(asked, f"EXPLAIN {sql}")  # a mistake in it is told now, as in the game
        return asked

    def wrong(self, asked, why):
        asked.wrong, asked.rows, asked.row = why, None, None
        self.tell(f"the database {asked.called} says: {why}", "wrong")
        return asked

    def tried(self, asked, sql):
        """The rows, or None and what is wrong with it"""
        if not asked.base:
            return None
        base, left = asked.base
        left[0], asked.wrong = 0, ""
        try:
            return base.execute(sql, asked.given)
        except (sqlite3.Error, sqlite3.Warning, OverflowError) as e:
            self.wrong(asked, "it takes too long" if "interrupted" in str(e) else str(e))
            return None

    def _SqlPrepareQueryCampaign(self, its, name, sql):
        return self.opens(("campaign", name.lower()), f'"{name}"', sql)

    def _SqlPrepareQueryObject(self, its, who, sql):
        return self.opens(("object", who), f"of {self.who(who)}", sql)

    def _SqlBindString(self, its, asked, name, value, *_):
        if isinstance(asked, Question):
            asked.given[name.lstrip("@:$")] = value
    _SqlBindInt = _SqlBindFloat = _SqlBindString

    def _SqlBindVector(self, its, asked, name, value):
        self._SqlBindString(its, asked, name, " ".join(f"{one:.6f}" for one in value))

    def _SqlBindJson(self, its, asked, name, value):
        self._SqlBindString(its, asked, name, None)  # what a window holds is only put together here

    def _SqlBindObject(self, its, asked, name, who, *_):
        """A thing as it is now. What stands in the table is only its number here"""
        kept, one = self.__dict__.setdefault("given_away", []), self.everyone.get(who)
        if one:
            kept.append({**vars(one), "has": {**one.has}})
        self._SqlBindString(its, asked, name, f"{THING}{len(kept)}" if one else None)

    def _SqlGetObject(self, its, asked, n, place, whose=0, *_):
        """The same thing once more, in the bag of whoever is named"""
        value, kept, owner = str(self.cell(asked, n)), self.__dict__.get("given_away", []), self.everyone.get(whose)
        if not value.startswith(THING) or not (at := number(value.removeprefix(THING))) or at > len(kept) or not owner:
            return NOBODY
        old = kept[at - 1]
        new = self.new(old["kind"], old["name"], old["tag"], old["resref"])
        vars(new).update({key: value for key, value in old.items() if key not in ("number", "gone", "items")}, has={**old["has"]})
        owner.items.append(new)
        self.tell(f"{owner} gets {new}")
        return new.number

    def _SqlStep(self, its, asked):
        if not isinstance(asked, Question) or asked.wrong and asked.rows is None:
            return 0
        if asked.rows is None:
            asked.rows = self.tried(asked, asked.sql)
        try:
            asked.row = asked.rows.fetchone() if asked.rows is not None else None
        except sqlite3.Error as e:
            self.wrong(asked, "it takes too long" if "interrupted" in str(e) else str(e))
        return int(asked.row is not None)

    def _SqlResetQuery(self, its, asked, clear=0):
        if isinstance(asked, Question):
            asked.rows, asked.row = None, None
            asked.given = Given() if clear else asked.given

    def _SqlGetError(self, its, asked):
        return asked.wrong if isinstance(asked, Question) else ""

    def cell(self, asked, n):
        return asked.row[n] if isinstance(asked, Question) and asked.row and 0 <= n < len(asked.row) else None

    def _SqlGetInt(self, its, asked, n):
        return number(self.cell(asked, n))

    def _SqlGetFloat(self, its, asked, n):
        return number(self.cell(asked, n), float)

    def _SqlGetString(self, its, asked, n):
        value = self.cell(asked, n)
        return "" if value is None else value.decode("cp1252", "replace") if isinstance(value, bytes) else str(value)

    def _SqlGetVector(self, its, asked, n):
        parts = self._SqlGetString(its, asked, n).split()
        return tuple(number(one, float) for one in parts) if len(parts) == 3 else (0.0, 0.0, 0.0)

    def _SqlGetColumnCount(self, its, asked):
        return len(asked.rows.description or ()) if isinstance(asked, Question) and asked.rows is not None else 0

    def _SqlGetColumnName(self, its, asked, n):
        return asked.rows.description[n][0] if 0 <= n < self._SqlGetColumnCount(its, asked) else ""

    def _SqlDestroyDatabase(self, its, who):
        self.__dict__.setdefault("bases", {}).pop(("object", who), None)
