"""What the game's compiler refuses, though it is right, made ready for it. The compiler that comes along (2.3.1, by niv) wants main() in the script itself, and stops at a function that is announced with a
value and written without one. Its newer version (2.4.2, https://github.com/niv/neverwinter.nim) takes both, and scripts of the original game need it: 31 of its 4,144 were refused, for they are x0_inc_skills or x2_inc_cutscene, or take one of them in.
Only the compiler sees what is made ready here: the code of nobody is changed"""
import re

LATIN = "cp1252"  # what the code of a script is written in
INCLUDE = re.compile(r'^[ \t]*#include[ \t]+"(\w+)"[^\n]*$', re.M)
BEGINS = re.compile(r"\b(?:void\s+main|int\s+StartingConditional)\s*\([^)]*\)\s*\{")
SILENT = re.compile(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*.*?(?:\*/|\Z)', re.S)  # "http://..." is no comment
DIFFER = re.compile(r"^(\w+)\.nss\((\d+)\): ERROR: FUNCTION IMPLEMENTATION AND DEFINITION DIFFER")
MOST = 40  # so many of them in one script


def silent(text):
    """Without comments, and each letter where it was: "void main()" in a comment begins nothing"""
    return SILENT.sub(lambda hit: hit[0] if hit[0][0] == '"' else re.sub(r"[^\n]", " ", hit[0]), text)


class Whole:
    """The compiler, and what it finds. finds(name) -> bytes or None"""

    def __init__(self, comp, finds):
        self.comp, self.own, self.ready, self.taken = comp, finds, {}, []

    def finds(self, name):
        return self.ready.get(name.lower()) or self.own(name)

    def text(self, name):
        return (self.finds(f"{name}.nss") or b"").decode(LATIN, "replace")

    def way_in(self, name, been=()):
        """[the scripts from this one to the one with main() in it], [] if there is none"""
        code = silent(self.text(name))
        if BEGINS.search(code):
            return [name]
        for one in map(str.lower, INCLUDE.findall(code)):
            if one not in (*been, name) and (further := self.way_in(one, (*been, name))):
                return [name, *further]
        return []

    def with_its_main(self, script):
        """Takes the include with main() into the script itself -> whether there is one"""
        way = self.way_in(script)
        for one in way[1:]:
            text = self.text(script)
            line = next(hit for hit in INCLUDE.finditer(silent(text)) if hit[1].lower() == one)
            self.ready[f"{script}.nss"] = (text[:line.start()] + self.text(one) + text[line.end():]).encode(LATIN, "replace")
        return len(way) > 1

    def without_its_value(self, name, line):
        """A function that is written as void and was announced as int is announced as void -> whether it is one"""
        text = self.text(name)
        code, at = silent(text), sum(map(len, text.splitlines(keepends=True)[:line - 1]))
        near = [hit for hit in re.finditer(r"\bvoid\s+(\w+)\s*\([^;{}]*\)\s*\{", code) if code.count("\n", 0, hit.start()) + 1 <= line + 1 and hit.end() >= at]
        if not near:
            return False
        said = next((hit for hit in re.finditer(rf"\b(\w+)(\s+{near[0][1]}\s*\([^;{{}}]*\)\s*;)", code[:near[0].start()]) if hit[1] != "void"), None)
        if not said:
            return False
        self.ready[f"{name}.nss"] = (text[:said.start(1)] + "void" + text[said.end(1):]).encode(LATIN, "replace")
        self.taken.append((name, near[0][1], said[1]))
        return True

    def compile(self, script):
        """-> what the compiler makes of it. Raises its CompilationError"""
        for _ in range(MOST):
            try:
                return self.comp.Compiler(self.finds, debug_info=False).compile(script)[0]
            except self.comp.CompilationError as err:
                said = err.message.split("\n")[0]
                if "NO FUNCTION MAIN" in said and f"{script}.nss" not in self.ready and self.with_its_main(script):
                    continue
                if (hit := DIFFER.match(said)) and self.without_its_value(hit[1].lower(), int(hit[2])):
                    continue
                raise
        return self.comp.Compiler(self.finds, debug_info=False).compile(script)[0]
