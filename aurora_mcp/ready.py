"""The calls that a wish needs, taken from its demands: what is written out there can be done by a program, one after another, without any model in between. Only what has no call, or what is still
missing after it, is left for somebody who thinks. See demands.py"""
import ast
import re

import demands

MOST = 12  # demands at once: their answer is counted before the next ones are begun
NOT_YET = ("...", "Ellipsis", "name of", "its name", "its code")  # a call with these words in it waits for something that only a reader can fill in


def calls(text):
    """The whole calls in a hint -> [(the tool, {name: value})]: in the order in which they stand there"""
    out, at = [], 0
    for hit in re.finditer(r"\b([a-z_]+)\(", text):
        if hit.start() < at:  # inside of the one before
            continue
        for end in (n for n in range(hit.end(), len(text)) if text[n] == ")"):
            try:
                tree = ast.parse(text[hit.start():end + 1], mode="eval").body
            except SyntaxError:
                continue
            if isinstance(tree, ast.Call) and not tree.args and all(one.arg for one in tree.keywords):
                try:
                    given = {one.arg: ast.literal_eval(one.value) for one in tree.keywords}
                except ValueError:  # something is still to be filled in
                    break
                if not any(word in str(value) for value in given.values() for word in NOT_YET):
                    out.append((tree.func.id, given))
                at = end
            break
    return out


def next_calls(some, tries, area="", most=MOST):
    """What comes next: -> ([(tool, {name: value})], [the demands that have no call]). All who come into one area come in one call, for they look at each other. tries: see demands.next_ones, here each
    of those that are taken is counted in it"""
    those = demands.next_ones(some, tries, most)
    if first := next((n for n, one in enumerate(those, 1) if "new_area(" in one.how), 0):
        those = those[:first]  # a new area comes with rooms and what stands in them: what is missing then, only the next count tells
    out, folk, without = [], {}, []
    for one in those:
        ready = calls(demands.filled(one, tries.get((one.start, one.words), 0), area))
        without += [] if ready else [one]
        for tool, given in ready:
            if tool == "new_area" and any(other.state == demands.THERE and other.place and other.place == given.get("name") for other in some):
                continue  # it stands already, and what is still missing there comes by other calls
            if tool == "make_person" and one.kind == "doing" and not any(other.kind == "person" for other in those):  # they are there: "a thief kneels" would be a second one
                given = given | {"who": re.sub(r"^(?:an?|one)\s+", "the ", re.sub(r",? without weapons", "", str(given.get("who", ""))), flags=re.I)}
            if tool == "make_person" and "name" not in given and one.kind == "person":
                if given.get("area") in folk:
                    folk[given["area"]]["who"] += "\n" + given["who"]
                    continue
                folk[given.get("area")] = given
            if (tool, given) not in out:
                out.append((tool, given))
    for one in those:
        tries[one.start, one.words] = tries.get((one.start, one.words), 0) + 1
    return next_calls(some, tries, area, most) if those and not out and not without else (out, without)  # a place that stands already is no reason to stop
