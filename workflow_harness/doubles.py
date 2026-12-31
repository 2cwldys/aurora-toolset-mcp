"""Names that stand for two things in one file. For the tests of two jobs on GitHub, and one of them has only a plain Python: so nothing but what comes with Python is imported here"""
import ast
import subprocess
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def doubles(text, file="<unknown>"):
    """Names that a file or a class gives twice, once at least to a function or a class: the later one takes the place of the other without a word -> [(name, its lines)]"""
    tree, out = ast.parse(text, file), []
    for whole in [tree, *(one for one in ast.walk(tree) if isinstance(one, ast.ClassDef))]:
        made, given = {}, {}
        for one in whole.body:
            if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if not any(isinstance(sort, ast.Attribute) for sort in one.decorator_list):  # @name.setter belongs to the same name
                    made.setdefault(one.name, []).append(one.lineno)
            elif isinstance(one, (ast.Assign, ast.AnnAssign)):
                for name in (name for aim in getattr(one, "targets", None) or [one.target] for name in ast.walk(aim) if isinstance(name, ast.Name) and isinstance(name.ctx, ast.Store)):
                    given.setdefault(name.id, []).append(one.lineno)
        out += [(name, sorted(lines + given.get(name, []))) for name, lines in made.items() if len(lines) > 1 or name in given]
    return out


def twice(ours):
    """What gives a name twice, in all programs of the project for which ours(file) is true, and what Python warns of while it reads them"""
    files = subprocess.run(["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.split("\n")
    with warnings.catch_warnings(record=True) as odd:
        warnings.simplefilter("always")
        out = [f"{file}: {name} in the lines {lines}" for file in files if file and ours(file) and (ROOT / file).is_file() for name, lines in doubles((ROOT / file).read_text("utf-8"), file)]
    return out + [f"{one.filename} in line {one.lineno}: {one.message}" for one in odd if issubclass(one.category, SyntaxWarning)]


APART = ("docs/", "nwntilemaker/")  # when these change, only the job of test_docs.py runs, so that one looks at them. The others: test_engine_rule.py
