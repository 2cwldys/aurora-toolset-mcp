"""A cutscene in a wish, and whether an area has it: for demands.WHOLE and demands.CHECKS. Nobody else hears these words: the altar that the camera circles is no second one. Library "cutscenes"."""
import json
import re

import demands
import directing
import filming
import filmtype
import notices
from demands import MISSING, THERE, WRONG, Demand
from notices import HOLE, WHENEVER

CAMERA = re.compile(r"\bthe\s+camera\b", re.I)
GOES_ON = re.compile(rf"^\W*(?:(?:and|then|now|next|finally|at\s+last|afterwards?|meanwhile|in\s+the\s+end)\b|(?:the\s+)?(?:camera|screen|music|view|picture)\b|he\b|she\b|they\b|it\b|fade|cut\s+to|zoom|{HOLE}|close-?\s?up|for\s+\w+\s+seconds)", re.I)


def sentences(wish):
    """(where it begins, the sentence, the same with each letter of a text as a hole)"""
    masked, begin = notices.QUOTE.sub(lambda hit: HOLE * len(hit[0]), wish), 0
    for end in [*(hit.end() for hit in re.finditer(rf"[.;!?\n]+(?=\s|$)|(?<={HOLE})\s+(?=[A-Z])", masked)), len(wish)]:
        if wish[begin:end].strip():
            yield begin, wish[begin:end], masked[begin:end]
        begin = end


def goes_on(words):
    """Whether a sentence behind a scene still tells what happens in it: "He walks to the door. Lightning strikes the altar." """
    if GOES_ON.match(words):
        return True
    if re.match(rf"^\W*(?:there\s+(?:is|are)|make|add|put|place|a\s+quest|an?\s+\w+\s+(?:sells|stands|sits)|{WHENEVER}\b)", words, re.I):
        return False
    script = directing.read(words)
    return bool(script.moments) and not script.lost


def hears(wish, so_far=()):
    out, some = [], list(sentences(wish))
    at = 0
    while at < len(some):
        begin, words, masked = some[at]
        at += 1
        if not (directing.IS_SCENE.search(masked) or CAMERA.search(masked)):
            continue
        end = begin + len(words)
        while at < len(some) and goes_on(some[at][1]):
            end = some[at][0] + len(some[at][1])
            at += 1
        start = begin + len(words) - len(words.lstrip())
        if not directing.read(wish[start:end]).moments and (hit := re.search(rf"\b(?:{WHENEVER})\b", masked)):
            start = begin + hit.start()
        said = wish[start:end].rstrip().rstrip(".;")
        if directing.read(said).moments:
            out.append(Demand(said, "scene", 1, start=start, how=f"make_cutscene(area=\"AREA\", what={json.dumps(said, ensure_ascii=False)})"))
    return out


def checks(demand, files, areas):
    if demand.kind != "scene":
        return None
    script = directing.read(demand.words)
    lines = [one.text for one in script.moments if one.do == "says"]
    best = None
    for area in areas:
        if f"{area}.git" not in files:
            continue
        for head, rows in filming.scenes_of(demands.opened(files[f"{area}.git"])).values():
            same = lambda text: " ".join(filmtype.plain(text).split())
            had = {same(row.get("text", "")) for row in rows if row["do"] == "says"}
            missing = [line for line in lines if same(line) not in had]
            shots = sum(row["do"] == "shot" for row in rows) >= min(1, sum(one.do == "shot" for one in script.moments))
            if not missing and not script.lost and shots and (not script.starts.when or head.get("when")):
                return THERE, ""
            best = best or (missing[0] if missing else "")
    how = f"make_cutscene(area=\"AREA\", what={json.dumps(demand.words, ensure_ascii=False)})"
    if best is None:
        return MISSING, "no area has such a cutscene"
    return WRONG, f"nobody says \"{notices.short(best, 40)}\" in it" if best else "it isn't what was asked for", False, how
