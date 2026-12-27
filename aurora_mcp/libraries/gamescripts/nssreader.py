"""Reads NWScript as far as it takes to say what a script does: which functions it calls, with what, for whom and behind which questions. Variables stand for what they were given, small functions of its own and of its
includes are opened up. It is no compiler: what it doesn't understand, it passes over.

An expression is a tuple: ("call", name, (what it is given)), ("word", name), ("text", "..."), ("number", 5), ("not", x), ("two", "+", x, y), ("either", question, x, y), ("part", x, field) or ("unknown",)."""
import re
from typing import NamedTuple

NOTES = re.compile(r'"(?:[^"\\\n]|\\.)*"|//[^\n]*|/\*.*?(?:\*/|\Z)', re.S)
TOKEN = re.compile(r'"(?:[^"\\\n]|\\.)*"|0[xX][0-9a-fA-F]+|\d+\.?\d*[fF]?|\.\d+[fF]?|[A-Za-z_]\w*|<=|>=|==|!=|&&|\|\||\+\+|--|[-+*/%&|^]=|<<|>>|[^\s]')
TYPES = frozenset("void int float string object location effect vector itemproperty event talent action sqlquery cassowary json struct const".split())
BINDS = {"||": 1, "&&": 2, "|": 3, "^": 4, "&": 5, "==": 6, "!=": 6, "<": 7, ">": 7, "<=": 7, ">=": 7, "<<": 8, ">>": 8, "+": 9, "-": 9, "*": 10, "/": 10, "%": 10}
YES, NO, UNKNOWN, SELF = ("number", 1), ("number", 0), ("unknown",), ("word", "OBJECT_SELF")
DEEP, LARGE, LONG = 4, 90, 900  # so deep functions are opened up, so large an expression may become, and so many statements one script may take
FLIP = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">"}


def bare(code):
    """The code without its remarks. What looks like one inside a text stays"""
    return NOTES.sub(lambda hit: hit[0] if hit[0][0] == '"' else " ", code)


class Function(NamedTuple):
    kind: str
    name: str
    takes: tuple  # ((name, its value when it is left out), ...)
    begins: int   # where its body stands in the tokens
    ends: int


class Source:
    """One script: what it includes, its functions, and the values that have a name"""
    def __init__(self, code):
        self.code = bare(code)
        self.includes = [name.lower() for name in re.findall(r'^[ \t]*#include[ \t]*"([^"\n]+)"', self.code, re.M)]
        self.tokens = TOKEN.findall(re.sub(r"^[ \t]*#[^\n]*", " ", self.code, flags=re.M))
        self.functions, self.values, self.read = {}, {}, {}
        self.scan()

    def close(self, at, opened="{", closed="}"):
        """The token behind the bracket that closes the one at this place"""
        depth, tokens = 0, self.tokens
        for n in range(at, len(tokens)):
            if tokens[n] == opened:
                depth += 1
            elif tokens[n] == closed:
                depth -= 1
                if not depth:
                    return n + 1
        return len(tokens)

    def scan(self):
        tokens, n, end = self.tokens, 0, len(self.tokens)
        while n < end - 2:
            if tokens[n] not in TYPES:
                n += 1
                continue
            if tokens[n] == "struct" and tokens[n + 2] == "{":
                n = self.close(n + 2)
                continue
            while tokens[n] in ("const", "struct") and n < end - 3:
                n += 1
            kind, name = tokens[n], tokens[n + 1]
            if tokens[n + 2] == "(":
                shut = self.close(n + 2, "(", ")")
                if shut < end and tokens[shut] == "{":
                    past = self.close(shut)
                    self.functions[name] = Function(kind, name, self.taken(n + 3, shut - 1), shut, past)
                    n = past
                else:
                    n = shut + 1
            else:
                stop = next((k for k in range(n + 2, end) if tokens[k] == ";"), end)
                if tokens[n + 2] == "=":
                    self.values[name] = (n + 3, stop)
                n = stop + 1

    def taken(self, at, stop):
        out, depth, part = [], 0, []
        for token in [*self.tokens[at:stop], ","]:
            if token == "," and not depth:
                if len(part) > 1 and part != ["void"]:
                    name = part[2] if part[0] == "struct" else part[1]
                    out.append((name, Reader(part[part.index("=") + 1:]).whole() if "=" in part else UNKNOWN))
                part = []
                continue
            depth += (token in "([") - (token in ")]")
            part.append(token)
        return tuple(out)

    def body(self, name):
        """The statements of a function, read when somebody asks for them"""
        if name not in self.read:
            one = self.functions[name]
            self.read[name] = Reader(self.tokens[one.begins:one.ends]).block()
        return self.read[name]

    def value(self, name):
        if name not in self.values:
            return None
        if ("value", name) not in self.read:
            begins, stop = self.values[name]
            self.read["value", name] = Reader(self.tokens[begins:stop]).whole()
        return self.read["value", name]


class Reader:
    """Tokens -> statements and expressions"""
    def __init__(self, tokens):
        self.tokens, self.n = [*tokens, ";"], 0

    def now(self):
        return self.tokens[self.n] if self.n < len(self.tokens) else ""

    def take(self, wanted=None):
        token = self.now()
        if wanted and token != wanted or not token:
            raise ValueError(f"{token!r} where {wanted!r} was expected")
        self.n += 1
        return token

    def whole(self):
        try:
            return self.expression()
        except (ValueError, IndexError):
            return UNKNOWN

    def expression(self, least=0):
        left = self.one()
        while True:
            sign = self.now()
            if sign == "=" and least == 0 or sign[-1:] == "=" and len(sign) == 2 and sign[0] in "+-*/%&|^":
                self.n += 1
                right = self.expression(0)
                left = ("set", left, right if sign == "=" else ("two", sign[0], left, right))
            elif sign == "?" and least == 0:
                self.n += 1
                first = self.expression(0)
                self.take(":")
                left = ("either", left, first, self.expression(0))
            elif (binds := BINDS.get(sign, 0)) and binds > least:
                self.n += 1
                left = ("two", sign, left, self.expression(binds))
            else:
                return left

    def one(self):
        token = self.take()
        if token == "(":
            out = self.expression()
            self.take(")")
        elif token == "!":
            return ("not", self.one())
        elif token in "-+~" and token:
            inner = self.one()
            return ("number", -inner[1]) if token == "-" and inner[0] == "number" else inner if token == "+" else ("two", "-", NO, inner)
        elif token in ("++", "--"):
            inner = self.one()
            return ("set", inner, ("two", token[0], inner, YES))
        elif token[0] == '"':
            out = ("text", token[1:-1])
        elif token[0].isdigit() or token[0] == "." and len(token) > 1:
            out = ("number", int(token, 16) if token[:2].lower() == "0x" else float(token.rstrip("fF")) if "." in token else int(token.rstrip("fF")))
        elif token[0].isalpha() or token[0] == "_":
            if self.now() == "(":
                self.n += 1
                given = []
                while self.now() != ")":
                    given.append(self.expression())
                    if self.now() == ",":
                        self.n += 1
                    elif self.now() != ")":
                        raise ValueError("a call without its end")
                self.n += 1
                out = ("call", token, tuple(given))
            else:
                out = {"TRUE": YES, "FALSE": NO}.get(token) or ("word", token)
        elif token == "[":  # [0.0, 0.0, 0.0]
            while self.now() != "]":
                self.take()
            self.take()
            out = UNKNOWN
        else:
            raise ValueError(f"{token!r} begins no expression")
        while True:
            if self.now() == ".":
                self.n += 1
                out = ("part", out, self.take())
            elif self.now() in ("++", "--"):
                sign = self.take()
                out = ("set", out, ("two", sign[0], out, YES))
            else:
                return out

    def block(self):
        """{ ... } or one statement -> [statements]"""
        if self.now() != "{":
            return [self.statement()]
        self.n += 1
        out = []
        while self.now() not in ("}", ""):
            out.append(self.statement())
        self.n += 1
        return out

    def statement(self):
        """One statement. A strange one is passed over up to its end"""
        begins = self.n
        try:
            return self.known()
        except (ValueError, IndexError):
            self.n = max(begins + 1, self.n)
            while self.now() not in (";", "}", "{", ""):
                self.n += 1
            if self.now() == ";":
                self.n += 1
            return ("lost",)

    def known(self):
        token = self.now()
        if token == "{":
            return ("block", self.block())
        if token == ";":
            self.n += 1
            return ("block", [])
        if token == "if":
            self.n += 1
            self.take("(")
            question = self.expression()
            self.take(")")
            then = self.block()
            other = []
            if self.now() == "else":
                self.n += 1
                other = self.block()
            return ("if", question, then, other)
        if token == "while":
            self.n += 1
            self.take("(")
            question = self.expression()
            self.take(")")
            return ("again", question, self.block())
        if token == "do":
            self.n += 1
            inside = self.block()
            self.take("while")
            self.take("(")
            question = self.expression()
            self.take(")")
            self.take(";")
            return ("again", question, inside)
        if token == "for":
            self.n += 1
            self.take("(")
            first = ("block", []) if self.now() == ";" else ("do", self.expression())
            self.take(";")
            question = YES if self.now() == ";" else self.expression()
            self.take(";")
            if self.now() != ")":
                self.expression()
            self.take(")")
            return ("block", [first, ("again", question, self.block())])
        if token == "switch":
            self.n += 1
            self.take("(")
            what = self.expression()
            self.take(")")
            self.take("{")
            cases = []
            while self.now() not in ("}", ""):
                if self.now() in ("case", "default"):
                    value = None if self.take() == "default" else self.expression()
                    self.take(":")
                    cases.append((value, []))
                else:
                    one = self.statement()
                    if cases:
                        cases[-1][1].append(one)
            self.n += 1
            return ("cases", what, cases)
        if token == "return":
            self.n += 1
            out = None if self.now() == ";" else self.expression()
            self.take(";")
            return ("back", out)
        if token in ("break", "continue"):
            self.n += 1
            self.take(";")
            return ("stop",)
        if token in TYPES and self.tokens[self.n + 1] != "(":
            while self.now() in ("const", "struct"):
                self.n += 1
            self.n += 1
            out = []
            while True:
                name, value = self.take(), None
                if self.now() == "=":
                    self.n += 1
                    value = self.expression()
                out.append(("let", name, value))
                if self.now() != ",":
                    break
                self.n += 1
            self.take(";")
            return ("block", out) if len(out) > 1 else out[0]
        out = self.expression()
        self.take(";")
        return ("do", out)


# ---- what an expression comes to --------------------------------------------------------------------------------------
def size(one, most=LARGE):
    """How many pieces an expression has, counted up to that many"""
    if not isinstance(one, tuple):
        return 0
    much = 1
    for part in one[1:]:
        for inner in part if isinstance(part, tuple) and part and isinstance(part[0], tuple) else (part,):
            much += size(inner, most - much)
            if much >= most:
                return most
    return much


def without(question):
    """The opposite of a question"""
    if question[0] == "not":
        return question[1]
    if question[0] == "number":
        return NO if question[1] else YES
    if question[0] == "two" and question[1] in FLIP:
        return ("two", FLIP[question[1]], question[2], question[3])
    if question[0] == "two" and question[1] in ("&&", "||"):
        return two("||" if question[1] == "&&" else "&&", without(question[2]), without(question[3]))
    return ("not", question)


def either(question, first, second):
    """first if the question is answered with yes, else second"""
    if question[0] == "number":
        return first if question[1] else second
    if first == second:
        return first
    if first[0] == "number" and second[0] == "number":
        if first[1] and not second[1]:
            return question if first == YES else ("either", question, first, second)
        if second[1] and not first[1] and second == YES:
            return without(question)
    if first == YES:
        return two("||", question, second)
    if first == NO:
        return two("&&", without(question), second)
    if second == NO:
        return two("&&", question, first)
    if second == YES:
        return two("||", without(question), first)
    return ("either", question, first, second)


def two(sign, a, b):
    """a and b put together, worked out as far as it goes"""
    if a[0] == "number" and b[0] == "number":
        x, y = a[1], b[1]
        try:
            done = {"+": lambda: x + y, "-": lambda: x - y, "*": lambda: x * y, "/": lambda: x // y if isinstance(x, int) and isinstance(y, int) else x / y, "%": lambda: x % y, "==": lambda: int(x == y), "!=": lambda: int(x != y),
                    "<": lambda: int(x < y), ">": lambda: int(x > y), "<=": lambda: int(x <= y), ">=": lambda: int(x >= y), "&&": lambda: int(bool(x and y)), "||": lambda: int(bool(x or y)), "|": lambda: x | y, "&": lambda: x & y}[sign]()
            return ("number", done)
        except (KeyError, ZeroDivisionError, TypeError):
            return UNKNOWN
    if sign == "+" and a[0] == "text" and b[0] == "text":
        return ("text", a[1] + b[1])
    if sign in ("&&", "||"):
        for one, other in ((a, b), (b, a)):
            if one[0] == "number":
                return other if bool(one[1]) == (sign == "&&") else one
        if a == b:
            return a
    if sign in FLIP:
        if a[0] == "either" and b[0] == "number":
            return either(a[1], two(sign, a[2], b), two(sign, a[3], b))
        if a[0] == "number" and b[0] != "number":  # 5 < x is x > 5
            return two({"<": ">", ">": "<", "<=": ">=", ">=": "<="}.get(sign, sign), b, a)
        if asks(a) and b in (YES, NO) and sign in ("==", "!="):
            return a if (b == YES) == (sign == "==") else without(a)
    return ("two", sign, a, b)


def asks(one):
    """Whether something is a question with yes or no for an answer"""
    return one[0] == "not" or one[0] == "two" and (one[1] in FLIP or one[1] in ("&&", "||")) or one[0] == "call" and one[1].startswith(("GetIs", "GetHas"))


# ---- what a script does -----------------------------------------------------------------------------------------------
class Deed(NamedTuple):
    """One call that does something"""
    what: str     # the function
    given: tuple  # what it is given, worked out
    by: tuple     # who does it: ("word", "OBJECT_SELF"), or whoever got the order
    when: tuple   # the questions on the way to it
    often: bool   # whether it stands in a loop
    late: float = 0.0  # so many seconds later


class Walk:
    """Goes through a script. find(name) gives the Source of an include, or None. closed(name): functions that have a meaning of their own and are not opened up"""
    def __init__(self, source, find, closed):
        self.source, self.find, self.closed = source, find, closed
        self.deeds, self.steps, self.asked, self.late = [], 0, [], 0.0  # asked: every question and every value on the way
        self.where, seen, line = {}, set(), [source]
        while line:  # an include has its own includes
            one = line.pop(0)
            for name in one.functions:
                self.where.setdefault(name, one)
            for name in one.values:
                self.where.setdefault(("value", name), one)
            for name in one.includes:
                if name not in seen and (more := find(name)):
                    seen.add(name)
                    line.append(more)

    def run(self, name, names=None, by=SELF, when=(), deep=0, often=False):
        """Goes through a function -> [(the questions on the way, what it gives back)]"""
        return self.block(self.where[name].body(name), dict(names or {}), by, when, deep, often)[0]

    def block(self, statements, names, by, when, deep, often):
        """-> ([(questions, what is given back)], whether it surely ends here)"""
        backs = []
        for one in statements:
            self.steps += 1
            if self.steps > LONG:
                return backs, True
            kind = one[0]
            if kind == "let":
                names[one[1]] = NO if one[2] is None else self.worked(one[2], names, by, when, deep, often)
            elif kind == "do":
                self.does(one[1], names, by, when, deep, often)
            elif kind == "back":
                backs.append((when, YES if one[1] is None else self.worked(one[1], names, by, when, deep, often)))
                return backs, True
            elif kind == "block":
                more, ends = self.block(one[1], names, by, when, deep, often)
                backs += more
                if ends:
                    return backs, True
            elif kind == "if":
                question = self.worked(one[1], names, by, when, deep, often)
                self.asked.append(question)
                if question[0] == "number":  # what is never done is left out
                    more, ends = self.block(one[2] if question[1] else one[3], names, by, when, deep, often)
                    backs += more
                    if ends:
                        return backs, True
                    continue
                first, second = dict(names), dict(names)
                more, ends = self.block(one[2], first, by, (*when, question), deep, often)
                rest, stops = self.block(one[3], second, by, (*when, without(question)), deep, often)
                backs += [*more, *rest]
                if ends and stops:
                    return backs, True
                if ends or stops:  # what comes after it is only for the others
                    names.update(second if ends else first)
                    when = (*when, without(question) if ends else question)
                else:
                    for name in first.keys() | second.keys():
                        a, b = first.get(name, UNKNOWN), second.get(name, UNKNOWN)
                        made = a if a == b else either(question, a, b)
                        names[name] = made if size(made) < LARGE else UNKNOWN
            elif kind == "again":
                question = self.worked(one[1], names, by, when, deep, often)
                self.asked.append(question)
                more, _ = self.block(one[2], names, by, (*when, question), deep, True)
                backs += more
            elif kind == "cases":
                what, before = self.worked(one[1], names, by, when, deep, often), dict(names)
                for value, inside in one[2]:
                    mine = dict(before)
                    question = ("two", "==", what, self.worked(value, names, by, when, deep, often)) if value else ("call", "otherwise", (what,))
                    more, _ = self.block(inside, mine, by, (*when, question), deep, often)
                    backs += more
                    names.update({name: made for name, made in mine.items() if made != before.get(name)})
        return backs, False

    def does(self, one, names, by, when, deep, often):
        if one[0] == "set":
            made = self.worked(one[2], names, by, when, deep, often)
            if one[1][0] == "word":
                names[one[1][1]] = made if size(made) < LARGE else UNKNOWN
            return
        if one[0] != "call":
            self.worked(one, names, by, when, deep, often)
            return
        name, given = one[1], one[2]
        if name in ("AssignCommand", "DelayCommand") and len(given) == 2:
            first, before = self.worked(given[0], names, by, when, deep, often), self.late
            self.late += first[1] if name == "DelayCommand" and first[0] == "number" else 0
            self.does(given[1], names, first if name == "AssignCommand" else by, when, deep, often)
            self.late = before
        elif name == "ActionDoCommand" and given:
            self.does(given[0], names, by, when, deep, often)
        elif name in self.where and not self.closed(name) and deep < DEEP:
            self.opened(name, given, names, by, when, deep, often)
        else:
            self.deeds.append(Deed(name, tuple(self.worked(part, names, by, when, deep, often) for part in given), by, when, often, self.late))

    def opened(self, name, given, names, by, when, deep, often):
        takes = self.where[name].functions[name].takes
        inner = {n: value for n, value in takes}
        inner.update({takes[n][0]: self.worked(part, names, by, when, deep, often) for n, part in enumerate(given[:len(takes)])})
        return self.run(name, inner, by, when, deep + 1, often)

    def worked(self, one, names, by=SELF, when=(), deep=0, often=False):
        """An expression with what its variables stand for"""
        kind = one[0]
        if kind == "word":
            if one[1] in names:
                return names[one[1]]
            if home := self.where.get(("value", one[1])):
                value = home.value(one[1])
                return self.worked(value, {}, by, when, DEEP, often) if value and size(value) < 12 else one
            return one
        if kind in ("text", "number", "unknown"):
            return one
        if kind == "not":
            return without(self.worked(one[1], names, by, when, deep, often))
        if kind == "two":
            made = two(one[1], self.worked(one[2], names, by, when, deep, often), self.worked(one[3], names, by, when, deep, often))
            return made if size(made) < LARGE else UNKNOWN
        if kind == "either":
            made = either(self.worked(one[1], names, by, when, deep, often), self.worked(one[2], names, by, when, deep, often), self.worked(one[3], names, by, when, deep, often))
            return made if size(made) < LARGE else UNKNOWN
        if kind == "part":
            return ("part", self.worked(one[1], names, by, when, deep, often), one[2])
        if kind == "set":
            self.does(one, names, by, when, deep, often)
            return names.get(one[1][1], UNKNOWN) if one[1][0] == "word" else UNKNOWN
        name, given = one[1], one[2]
        if name in self.where and not self.closed(name) and deep < DEEP and self.where[name].functions[name].kind != "void":
            backs = self.opened(name, given, names, by, when, deep, often)
            if backs and self.steps <= LONG:
                made = come_to(backs, when)
                if size(made) < LARGE and made != UNKNOWN:
                    return made
        made = ("call", name, tuple(self.worked(part, names, by, when, deep, often) for part in given))
        if not name.startswith(("Get", "Is", "Effect", "Location", "Vector", "ItemProperty", "Event", "Talent")):
            self.deeds.append(Deed(name, made[2], by, when, often))  # CreateItemOnObject gives the thing back, but it does something as well
        return made if size(made) < LARGE else ("call", name, ())


def come_to(backs, before=()):
    """[(questions, what is given back)] -> one expression. before: the questions that were answered before it was asked"""
    out = NO
    for when, value in reversed(backs):
        for question in reversed(when[len(before):]):
            value = either(question, value, out) if question[0] != "again" else value
        out = value if len(when) > len(before) or out == NO else value
    return out


def names_in(one, kind="call"):
    """The names of all calls in an expression, or its texts"""
    if isinstance(one, tuple):
        if one and one[0] == kind and len(one) > 1 and isinstance(one[1], str):
            yield one[1]
        for part in one:
            if isinstance(part, tuple):
                yield from names_in(part, kind)


def calls_in(expressions):
    """{function: [its calls, each once]} in all of these expressions"""
    out, waiting = {}, list(dict.fromkeys(expressions))[::-1]
    while waiting:
        one = waiting.pop()
        if len(one) > 2 and one[0] == "call":
            out.setdefault(one[1], {})[one] = True
            waiting.extend(reversed(one[2]))
        else:
            waiting.extend(part for part in reversed(one) if isinstance(part, tuple))
    return {name: list(calls) for name, calls in out.items()}


def parts_in(one, name):
    """All calls of one function in an expression"""
    if isinstance(one, tuple):
        if len(one) > 2 and one[0] == "call" and one[1] == name:
            yield one
        for part in one:
            if isinstance(part, tuple):
                yield from parts_in(part, name)
