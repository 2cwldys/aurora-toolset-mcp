"""How large a place should be, what belongs in it for which level, and how far a module leads. scope.py compares places with those of the game's own campaigns, climb.py reckons with experience.
Both answer the tool grade of the library levels, so nobody has to learn another one"""
import climb
import grading
import scope
import yardstick
from module_check import load_gff
from shelf import Library, bench


def fights_in(built):
    """How many fights wait in the areas of a saved module"""
    yard = yardstick.Yard(built.haks)
    return sum(len(yardstick.fights(load_gff(data)[0], built.files, yard)) for name, data in built.files.items() if name.endswith(".git"))


here = Library(__file__, "1.0", "how large a place should be, what belongs in it for which level, and how far the fights of a module lead: ask grade", needs=("levels",),
               parts=[["size", r"\b(?:how (?:large|big)|what belongs|(?:large|big|full) enough|too (?:large|big|small|empty|full|crowded))\b", "grade(the area or \"\", the user's words about it)"],
                      ["experience", r"\b(?:experience|xp|how far .* (?:get|leads?|goes?)|enough for (?:a )?levels?)\b", "grade(\"\", the user's words about it)"]],
               words=r"\b(?:how (?:large|big|far)|how many (?:rooms|fights|areas|chests|traps|people)|(?:large|big|full) enough|enough for (?:a )?levels?|too (?:large|big|small|empty|full|crowded)|what belongs|experience|xp)\b",
               tries=[("an old crypt with five chambers, and skeletons in the first one for level 8", {"somebody to fight": lambda old, new: fights_in(new) >= 1}),
                      ("is the crypt too empty for level 8? If it is, add fights until it has as many as usual", {
                          "as many fights as usual": lambda old, new: fights_in(new) >= scope.usual("crypt", 8)["fights"][0],
                          "no other area": lambda old, new: [*new.areas] == [*old.areas] != []})])


def rooms(code):
    """How many rooms an area has, without stairs and other ways out"""
    work = bench.jobs()
    every = work.indoors(code)
    return len(work.in_order(code, every)) if every else None


def of_size(area, what, files, haks):
    return scope.answer(area, what, files, haks, rooms)


grading.ASKED += [(climb.means, climb.answer), (scope.means, of_size)]
