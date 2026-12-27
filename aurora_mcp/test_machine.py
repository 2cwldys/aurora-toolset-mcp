"""python test_machine.py: compiled scripts are run without the game"""
import unittest

import machine

try:
    from nwn.nwscript import comp  # a part of it is made for each kind of computer
except (ImportError, OSError):
    comp = None
GAME = """#define ENGINE_NUM_STRUCTURES 1
#define ENGINE_STRUCTURE_0 effect
int TRUE = 1;
int FALSE = 0;
void Say(string sWhat, int nLoud=FALSE); // void Not(int n);
void DelayCommand(float fSeconds, action aActionToDelay);
string IntToString(int nInteger);
string FloatToString(float fFloat, int nWidth=18, int nDecimals=9);
vector Vector(float x=0.0f, float y=0.0f, float z=0.0f);
object Me();
"""


def ran(code, most=machine.MOST):
    """What a script says, each with the second in which it does, and what it leaves"""
    files = {"nwscript.nss": GAME.encode(), "t.nss": code.encode()}
    made = comp.Compiler(files.get, debug_info=False).compile("t")[0]
    said, waits = [], []

    def calls(its, given):
        if its.name == "Say":
            said.append(given[0])
        elif its.name == "DelayCommand":
            waits.append(given)
        return {"IntToString": lambda: str(given[0]), "FloatToString": lambda: f"{given[0]:g}", "Vector": lambda: tuple(given), "Me": lambda: 100}.get(its.name, lambda: None)()
    one = machine.Machine(made, machine.functions(GAME), calls, lambda kind: {3: 0, 4: 0.0, 5: "", 6: 1}.get(kind), lambda number: 100 if number == 0 else 1, most)
    left = one.run()
    for wait, later in waits:
        said.append(f"after {wait:g}:")
        one.run(later)
    return said, left


class Read(unittest.TestCase):
    def test_the_functions_stand_in_the_order_in_which_they_are_called(self):
        every = machine.functions(GAME)
        self.assertEqual([one.name for one in every], ["Say", "DelayCommand", "IntToString", "FloatToString", "Vector", "Me"])  # and none out of a remark
        self.assertEqual(every[0], machine.Function("void", "Say", (("string", "sWhat", None), ("int", "nLoud", "FALSE"))))
        self.assertEqual(machine.constants(GAME), {"TRUE": 1, "FALSE": 0})

    def test_what_is_no_script_is_refused(self):
        with self.assertRaisesRegex(machine.Trouble, "no compiled script"):
            machine.Machine(b"GFF V3.2", [], None, None)

    def test_whole_numbers_are_as_the_game_has_them(self):
        self.assertEqual((machine.whole(2 ** 31), machine.cut(-7, 2), machine.sum_of(0x18, "ii", -7, 3)), (-2 ** 31, -3, -1))


@unittest.skipUnless(comp, "needs the compiler")
class Runs(unittest.TestCase):
    def test_functions_structures_vectors_and_loops(self):
        said, left = ran("""struct two { int a; vector v; string s; };
struct two Made(int n) { struct two t; t.a = n; t.v = Vector(1.0, 2.0, 3.0) * 2.0; t.s = "x" + IntToString(n); return t; }
int Times(int n) { if (n < 2) return 1; return n * Times(n - 1); }
void main() {
    struct two t = Made(5), u = t; vector v = t.v + Vector(0.5);
    if (u == t) Say("same"); u.v.y = 9.0; if (u != t) Say(FloatToString(u.v.y));
    Say(t.s + " " + FloatToString(v.x) + " " + IntToString(Times(6)) + " " + IntToString(1 << 4 | 1) + " " + IntToString(~5) + IntToString(!5));
    int i; for (i = 0; i < 4; i++) { if (i == 1) continue; if (i == 3) break; Say(IntToString(i)); }
    switch (t.a) { case 1: Say("one"); break; case 5: Say("five"); default: Say("on"); }
}""")
        self.assertEqual((said, left), (["same", "9", "x5 2.5 720 17 -60", "0", "2", "five", "on"], []))

    def test_what_is_put_off_keeps_what_it_knew(self):
        said, _ = ran("""int nAll = 7; int nMore = 9;
void Later(int n) { Say(IntToString(n + nMore)); }
void main() { int i; for (i = 0; i < 2; i++) DelayCommand(IntToString(i) == "0" ? 1.0 : 2.5, Later(nAll + i)); nAll++; nMore = 0; Say(IntToString(nAll)); }""")
        self.assertEqual(said, ["8", "after 1:", "16", "after 2.5:", "17"])

    def test_a_condition_leaves_its_answer(self):
        self.assertEqual(ran("int StartingConditional() { return OBJECT_SELF == Me() && OBJECT_INVALID != Me(); }")[1], [1])

    def test_what_never_ends_is_stopped(self):
        with self.assertRaisesRegex(machine.Trouble, "TOO MANY INSTRUCTIONS"):
            ran("void main() { while (TRUE) Say(\"\"); }", 5000)
        with self.assertRaisesRegex(machine.Trouble, "divides by zero"):
            ran("void main() { int n; n = 5 / n; }")


if __name__ == "__main__":
    unittest.main()
