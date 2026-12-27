"""Runs a compiled script (.ncs) without the game. The game's compiler turns NWScript into steps for a small machine with one stack: put a number on it, add two, jump, call the function 221 of the game. This is that
machine. What a function of the game does is not known here: `calls` is asked, see tryout.py.

Learned by compiling small scripts and reading what came out: the stack has cells of four bytes and is counted from its end, a vector takes three, the first thing a function is given lies on top, and where the
globals end is the place that BP keeps."""
import re
import struct
from typing import NamedTuple

HEAD = b"NCS V1.0B"
MOST = 1_000_000  # steps. The game gives up by itself, too, with TOO MANY INSTRUCTIONS
WIDE = 2 ** 32
INT, FLOAT, STRING, OBJECT = 3, 4, 5, 6
LOCATION, JSON = 0x12, 0x17
PAIR = {0x20: "ii", 0x21: "ff", 0x25: "if", 0x26: "fi", 0x23: "ss", 0x3A: "vv", 0x3B: "vf", 0x3C: "fv"}
VOID, ACTION = "void", "action"


class Trouble(Exception):
    """What would stop it in the game, too, in words"""


class Function(NamedTuple):
    """One of the game's own, as nwscript.nss calls it"""
    gives: str
    name: str
    takes: tuple  # ((kind, name, what it is without being told, or None), ...)


class Later(NamedTuple):
    """A piece of a script that runs at another time or for somebody else: what DelayCommand and AssignCommand are given"""
    at: int
    stack: tuple
    base: int


def functions(source):
    """The game's functions in the order in which a compiled script counts them -> [Function]"""
    source = re.sub(r"//[^\n]*", "", source)
    out = []
    for gives, name, given in re.findall(r"^[ \t]*(\w+)\s+(\w+)\s*\(([^;{}]*?)\)\s*;", source, re.M):
        takes = [re.match(r"\s*(\w+)\s+(\w+)\s*(?:=\s*(.+?))?\s*$", one, re.S) for one in re.split(r",(?![^\[(]*[\])])", given) if one.strip()]
        out.append(Function(gives, name, tuple((one[1], one[2], one[3]) for one in takes)))
    return out


def constants(source):
    """{name: value} of the game's own numbers and texts"""
    out = {}
    for kind, name, value in re.findall(r"^[ \t]*(int|float|string)\s+([A-Z]\w+)\s*=\s*(\"[^\"]*\"|[^;]+);", source, re.M):
        try:
            out[name] = value.strip('"') if kind == "string" else float(value.rstrip("fF ")) if kind == "float" else int(value, 0)
        except ValueError:  # one that is said by another
            out[name] = out.get(value.strip(), 0)
    return out


def whole(number):
    """As the machine keeps it: 32 bits, with a sign"""
    number %= WIDE
    return number - WIDE if number >= WIDE // 2 else number


def cut(a, b):
    """A whole number divided as C does it: towards zero"""
    if not b:
        raise Trouble("It divides by zero")
    return whole(int(abs(a) // abs(b)) * (1 if (a < 0) == (b < 0) else -1))


MATH = {
    0x06: lambda a, b: int(bool(a and b)), 0x07: lambda a, b: int(bool(a or b)), 0x08: lambda a, b: whole(a | b), 0x09: lambda a, b: whole(a ^ b), 0x0A: lambda a, b: whole(a & b),
    0x0D: lambda a, b: int(a >= b), 0x0E: lambda a, b: int(a > b), 0x0F: lambda a, b: int(a < b), 0x10: lambda a, b: int(a <= b),
    0x11: lambda a, b: whole(a << (b & 31)), 0x12: lambda a, b: whole(a >> (b & 31)), 0x13: lambda a, b: whole((a % WIDE) >> (b & 31)),
}


def sum_of(code, kind, a, b):
    """+ - * / % of numbers, texts and vectors"""
    if kind in ("vv", "vf", "fv"):
        if kind == "vv":
            return tuple(x + y if code == 0x14 else x - y for x, y in zip(a, b))
        v, f = (a, b) if kind == "vf" else (b, a)
        if code == 0x17 and not f:
            raise Trouble("It divides by zero")
        return tuple(x * f if code == 0x16 else x / f for x in v)
    if code == 0x14:
        return a + b if kind != "ii" else whole(a + b)
    if code == 0x15:
        return a - b if kind != "ii" else whole(a - b)
    if code == 0x16:
        return a * b if kind != "ii" else whole(a * b)
    if code == 0x18:
        return whole(a - cut(a, b) * b)
    if kind == "ii":
        return cut(a, b)
    if not b:
        raise Trouble("It divides by zero")
    return a / b


class Machine:
    """calls(function, given) -> what the function of the game gives back. nothing(kind) -> what a variable of this kind holds before anybody puts something into it"""
    def __init__(self, code, functions, calls, nothing, someone=lambda number: number, most=MOST):
        """someone(0 for OBJECT_SELF, 1 for OBJECT_INVALID) -> who that is just now"""
        if not code.startswith(HEAD):
            raise Trouble("This is no compiled script")
        self.code, self.functions, self.calls, self.nothing, self.someone, self.left = code, functions, calls, nothing, someone, most

    def run(self, later=None):
        """From its beginning, or from a piece that was put off -> what is left on the stack: of a condition its answer"""
        code, stack, back = self.code, list(later.stack) if later else [], []
        at, base, held = (later.at, later.base, None) if later else (13, 0, None)

        def take(kind):
            if kind == "v":
                out = tuple(stack[-3:])
                del stack[-3:]
                return out
            return stack.pop()

        def put(value):
            stack.extend(value) if type(value) is tuple else stack.append(value)  # a vector lies there as three

        while at < len(code):
            self.left -= 1
            if self.left < 0:
                raise Trouble("It never ends. The game stops such a script with TOO MANY INSTRUCTIONS")
            step, kind = code[at], code[at + 1]
            if step in (0x01, 0x03, 0x26, 0x27):  # copies between the top and a place farther down
                far, size = struct.unpack_from(">ih", code, at + 2)
                size, begin = size // 4, (base if step > 0x20 else len(stack)) + far // 4
                if step in (0x03, 0x27):
                    stack.extend(stack[begin:begin + size])
                else:
                    stack[begin:begin + size] = stack[-size:]
                at += 8
            elif step == 0x02:
                stack.append(self.nothing(kind))
                at += 2
            elif step == 0x04:
                if kind in (STRING, JSON):
                    size = struct.unpack_from(">H", code, at + 2)[0]
                    stack.append(code[at + 4:at + 4 + size].decode("cp1252", "replace") if kind == STRING else self.nothing(kind))
                    at += 4 + size
                else:
                    value = struct.unpack_from(">f" if kind == FLOAT else ">i", code, at + 2)[0]
                    stack.append(value if kind in (INT, FLOAT) else self.someone(value) if kind == OBJECT else self.nothing(kind))
                    at += 6
            elif step == 0x05:
                number, many = struct.unpack_from(">HB", code, at + 2)
                if number >= len(self.functions):
                    raise Trouble(f"It calls the function {number}, which this game doesn't have. Was it compiled for a newer one?")
                its, given = self.functions[number], []
                for what, *_ in its.takes[:many]:
                    given.append(held if what == ACTION else take("v" if what == "vector" else what))
                answer = self.calls(its, given)
                if its.gives != VOID:
                    put(answer)
                at += 5
            elif step in (0x0B, 0x0C):
                size = 1
                if kind == 0x24:
                    size = struct.unpack_from(">H", code, at + 2)[0] // 4
                    at += 2
                right = stack[-size:]
                del stack[-size:]
                same = stack[-size:] == right
                stack[-size:] = [int(same == (step == 0x0B))]
                at += 2
            elif step in MATH:
                right = stack.pop()
                stack[-1] = MATH[step](stack[-1], right)
                at += 2
            elif 0x14 <= step <= 0x18:
                pair = PAIR.get(kind)
                if not pair:
                    raise Trouble(f"It reckons with something that is no number (at {at})")
                right = take(pair[1])
                put(sum_of(step, pair, take(pair[0]), right))
                at += 2
            elif step == 0x19:
                stack[-1] = whole(-stack[-1]) if kind == INT else -stack[-1]
                at += 2
            elif step == 0x1A:
                stack[-1] = whole(~stack[-1])
                at += 2
            elif step == 0x22:
                stack[-1] = int(not stack[-1])
                at += 2
            elif step == 0x1B:
                if down := struct.unpack_from(">i", code, at + 2)[0] // -4:
                    del stack[-down:]
                at += 6
            elif step in (0x1D, 0x1E, 0x1F, 0x25):
                far = struct.unpack_from(">i", code, at + 2)[0]
                if step == 0x1E:
                    back.append(at + 6)
                goes = step in (0x1D, 0x1E) or bool(stack.pop()) == (step == 0x25)
                at += far if goes else 6
            elif step == 0x20:
                if not back:
                    break
                at = back.pop()
            elif step == 0x21:  # takes a piece off the top, but keeps something in the middle of it
                size, begin, keeps = (one // 4 for one in struct.unpack_from(">hhh", code, at + 2))
                piece = stack[-size:]
                stack[-size:] = piece[begin:begin + keeps]
                at += 8
            elif step in (0x23, 0x24, 0x28, 0x29):
                place = (base if step in (0x28, 0x29) else len(stack)) + struct.unpack_from(">i", code, at + 2)[0] // 4
                stack[place] = whole(stack[place] + (1 if step in (0x24, 0x29) else -1))
                at += 6
            elif step == 0x2A:
                stack.append(base)
                base = len(stack) - 1
                at += 2
            elif step == 0x2B:
                base = stack.pop()
                at += 2
            elif step == 0x2C:
                globals_, locals_ = (one // 4 for one in struct.unpack_from(">ii", code, at + 2))
                held = Later(at + kind, (*stack[base - globals_:base], *(stack[-locals_:] if locals_ else ())), globals_)
                at += 10
            elif step == 0x1C:  # how the first compilers did the same: they kept all of it
                held = Later(at + kind, tuple(stack), base)
                at += 2
            elif step == 0x2D:
                at += 2
            else:
                raise Trouble(f"It has a step that nobody knows ({step:#x} at {at})")
        return stack
