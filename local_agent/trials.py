"""How well does a model build? The same everyday wishes for each, typed one after the other as a person would, and then a look into the saved module: is the king there, does he wear
clothes, does he speak, does anybody stand in a heap? Each run makes a new module and deletes it again.

    runtime\\python.exe local_agent\\trials.py                    all wishes, with your model
    runtime\\python.exe local_agent\\trials.py hall --keep         only these, and the module stays
    runtime\\python.exe local_agent\\trials.py --model qwen3.5:4b  another model
"""
import argparse
import asyncio
import datetime
import itertools
import json
import math
import os
import re
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "local_agent"), str(ROOT / "aurora_mcp")]
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import environ

import agent
import creatures
import dialogs
import furniture
import gameplay
import plans
import wardrobe
from engine import Problem
from module_check import load_gff, objects_in, read_module

RESULTS = ROOT / "aurora_mcp" / "agent_data" / "trials.json"
LONGEST = 900  # seconds for one wish
CHEST, CLOAK, RIGHT = 2, 64, 16  # slots, as the game counts them
HOUSES = r"(?:house|home|cottage|hut|cabin|inn|farm\w*|villa|shack|tavern|shop|building)s?\b"
SERVES = r"servant|maid|butler|guard|cook|chef|steward|page|attendant|footman|knight|jester|waiter|cupbearer|chamberlain|advis\w+|counsel\w*"


class Built:
    """What a saved module holds, in the words of the checks"""
    def __init__(self, path=None):
        self.files = {name.lower(): data for name, data in read_module(path).items()} if path else {}
        self.haks = tuple(str(one["Mod_Hak"]) for one in load_gff(self.files["module.ifo"])[0].get("Mod_HakList", [])) if self.files else ()
        self.plan = plans.Plan(self.files, self.haks)
        self.areas = {name[:-4]: load_gff(data)[0] for name, data in self.files.items() if name.endswith(".are")}
        self.people, self.things = [], []
        for area in self.areas:
            git = load_gff(self.files[f"{area}.git"])[0]
            for one in git.get("Creature List", []):
                worn = {item.struct_id: creatures.called(wardrobe.blueprint(str(item.get("EquippedRes") or item.get("TemplateResRef")).lower(), self.files, self.haks) or item).lower() for item in one.get("Equip_ItemList", [])}
                talk = self.files.get(f"{str(one.get('Conversation', '')).lower()}.dlg")
                self.people.append({"area": area, "words": f"{creatures.called(one)} {one.get('Tag', '')} {one.get('TemplateResRef', '')}".lower().replace("_", " "), "at": (float(one["XPosition"]), float(one["YPosition"])), "worn": worn,
                                    "fields": one, "says": " ".join(line["text"] for line in dialogs.every(dialogs.lines_in(talk))) if talk else ""})
            for one in git.get("Placeable List", []):
                code = str(one.get("TemplateResRef", "")).lower()
                self.things.append({"area": area, "code": code, "words": f"{creatures.called(one)} {code} {furniture.ROLE_OF.get(code, '')}".lower(), "at": (float(one["X"]), float(one["Y"])), "own": f"{code}.utp" in self.files})
            self.things += [{"area": area, "code": "", "words": b["name"].lower(), "at": ((b["tile"][0] + 0.5) * 10, (b["tile"][1] + 0.5) * 10), "own": False} for b in self.plan.standing(area)]
        self.sounds = [" ".join(str(s["Sound"]) for s in one.get("Sounds", [])).lower() for name, data in self.files.items() if name.endswith(".git") for one in load_gff(data)[0].get("SoundList", [])]

    def who(self, words):
        """words: a pattern, for the beginning of a word in the name, the tag or the blueprint"""
        return [one for one in self.people if re.search(rf"\b(?:{words})", one["words"])]

    def what(self, words):
        return [one for one in self.things if re.search(rf"\b(?:{words})", one["words"])]

    def inside(self, area):
        return bool(self.plan.tileset(area).interior)

    def heaped(self, near=0.9):
        return [(a["words"], b["words"]) for a, b in itertools.combinations(self.people, 2) if a["area"] == b["area"] and math.dist(a["at"], b["at"]) < near]


def beside(some, others, meters=5):
    return any(a["area"] == b["area"] and math.dist(a["at"], b["at"]) <= meters for a in some for b in others)


def words_for(area):
    return creatures.called({"FirstName": area.get("Name")})


# {name: [(what the user types, [(what must be right then, check(module before, module after))])]}
TRIALS = {
    "hall": [
        ("I want to make a dining hall filled with the king and his loyal servants. Do their dialogue and clothes, and make it a castle interior.", [
            ("a room inside", lambda old, new: any(map(new.inside, new.areas))),
            ("a table, and a throne or chairs", lambda old, new: bool(new.what(".*table") and new.what(".*throne|.*chair|.*bench"))),
            ("the king", lambda old, new: bool(new.who("king"))),
            ("three servants or more", lambda old, new: len(new.who(SERVES)) >= 3),
            ("the king wears clothes of a king", lambda old, new: any(CHEST in one["worn"] and not re.search("commoner|peasant", one["worn"][CHEST]) for one in new.who("king"))),
            ("the servants are dressed", lambda old, new: bool(new.who(SERVES)) and all(CHEST in one["worn"] for one in new.who(SERVES))),
            ("the king speaks", lambda old, new: any(one["says"] for one in new.who("king"))),
            ("a servant speaks", lambda old, new: any(one["says"] for one in new.who(SERVES))),
            ("nobody stands in somebody else", lambda old, new: bool(new.people) and not new.heaped())]),
        ("give the king a red cloak", [
            ("a red cloak", lambda old, new: any(CLOAK in one["worn"] for one in new.who("king"))),
            ("still one king", lambda old, new: len(new.who("king")) == max(1, len(old.who("king"))))])],
    "village": [
        ("a small village in a forest with a well in the middle and three houses", [
            ("outside", lambda old, new: any(not new.inside(area) for area in new.areas)),
            ("three houses", lambda old, new: len(new.what(HOUSES)) >= 3),
            ("a well", lambda old, new: bool(new.what(".*well")))]),
        ("put a guard with a spear next to the well who says hello", [
            ("a guard with a spear", lambda old, new: any("spear" in " ".join(one["worn"].values()) or "halberd" in one["worn"].get(RIGHT, "") for one in new.who("guard"))),
            ("next to the well", lambda old, new: beside(new.who("guard"), new.what(".*well"))),
            ("who says hello", lambda old, new: any(re.search("hello", one["says"], re.I) for one in new.who("guard")))]),
        ("make it dark and foggy", [("fog", lambda old, new: any(int(area.get("SunFogAmount", 0)) + int(area.get("MoonFogAmount", 0)) >= 10 for area in new.areas.values()))]),
        ("I want to hear crows now and then during the day", [("crows", lambda old, new: any(re.search("crow|raven|bird", sound) for sound in new.sounds))]),
        ("a box of black metal with an X lattice beside the well", [
            ("a box of its own", lambda old, new: any(one["own"] for one in new.things) and len(new.things) > len(old.things)),
            ("beside the well", lambda old, new: beside([one for one in new.things if one["own"]], new.what(".*well")))]),
        ("make the village 4 tiles larger in the east", [("4 tiles wider", lambda old, new: any(int(new.areas[area]["Width"]) == int(old.areas[area]["Width"]) + 4 for area in new.areas if area in old.areas)),
                                                         ("nothing was lost", lambda old, new: len(new.things) >= len(old.things) and len(new.people) >= len(old.people))]),
        ("rename the village to Oakhollow", [("Oakhollow", lambda old, new: any("oakhollow" in words_for(area).lower() for area in new.areas.values()))]),
        ("make the inside of one of the houses", [("another area, inside", lambda old, new: len(new.areas) > len(old.areas) and any(new.inside(area) for area in new.areas)),
                                                  ("with a way there and back", lambda old, new: len(gameplay.transitions(new.files)[0]) >= 2)])],
    "tiefling": [
        ("show me a red skinned tiefling blackguard in black armor with a purplish red glowing axe", [("only shown", lambda old, new: not new.who(".*tiefling"))]),
        ("yes, make it, in a small dark cave", [
            ("the tiefling", lambda old, new: bool(new.who(".*tiefling"))),
            ("in armor, with an axe", lambda old, new: any(CHEST in one["worn"] and "axe" in " ".join(one["worn"].values()) for one in new.who(".*tiefling"))),
            ("red skin", lambda old, new: any(int(one["fields"].get("Color_Skin", 0)) for one in new.who(".*tiefling"))),
            ("in a cave", lambda old, new: any(new.inside(area) or "cave" in words_for(new.areas[area]).lower() for area in new.areas))])]}


class Typist(agent.Terminal):
    """Types the next wish when the last one is done, and looks into the module in between"""
    def __init__(self, wishes, folder, seconds=LONGEST):
        self.wishes, self.folder, self.seconds, self.began, self.steps, self.rows, self.timer = list(wishes), folder, seconds, time.time(), 0, [], None
        self.there, self.before, self.path = {path: path.stat().st_mtime for path in folder.glob("*.mod")}, Built(), None
        super().__init__()

    def _read(self):
        """Nobody else types"""

    def step(self, *words):
        self.steps += 1
        return super().step(*words)

    def new_ones(self):
        """The modules of this run, the newest first"""
        return sorted((path for path in self.folder.glob("*.mod") if self.there.get(path) != path.stat().st_mtime), key=lambda path: -path.stat().st_mtime)

    def look(self):
        """Is it right, what was built for the wish before?"""
        words, checks = self.wishes.pop(0)
        self.path = next(iter(self.new_ones()), None)
        now = Built(self.path)
        right = {}
        for name, check in checks:
            try:
                right[name] = bool(check(self.before, now))
            except (KeyError, ValueError, IndexError, TypeError) as err:
                right[name], _ = False, self.note(f"{name}: {type(err).__name__} {err}")
        self.rows.append({"wish": words, "right": right, "seconds": round(time.time() - self.began), "steps": self.steps})
        self.before = now

    async def next(self):
        if self.timer:
            self.timer.cancel()
            await asyncio.to_thread(self.look)
        if not self.wishes:
            return "/quit"
        self.began, self.steps = time.time(), 0
        self.timer = threading.Timer(self.seconds, lambda: self.on_escape())
        self.timer.start()
        return self.wishes[0][0]


def tried(name, model, keep=False):
    """-> [{"wish", "right": {check: bool}, "seconds", "steps"}]"""
    typist = Typist(TRIALS[name], Path(environ.resolve_alias(environ.Alias.MODULES)))
    agent.Terminal, usual = lambda: typist, agent.Terminal
    try:
        asyncio.run(agent.talk(model))
    finally:
        agent.Terminal = usual
        if typist.timer:
            typist.timer.cancel()
        for path in typist.new_ones():
            if path not in typist.there and not keep:
                for one in (path, path.with_suffix(".BackupMod")):
                    one.unlink(missing_ok=True)
    return typist.rows


def table(rows):
    """The results as a table for people"""
    lines = ["| Wish | Right | Seconds | Steps |", "|---|---|---|---|"]
    for row in rows:
        missed = [name for name, fine in row["right"].items() if not fine]
        lines.append(f"| {row['wish']} | {sum(row['right'].values())} of {len(row['right'])}" + (f", missing: {', '.join(missed)}" if missed else "") + f" | {row['seconds']} | {row['steps']} |")
    right, every = sum(sum(row["right"].values()) for row in rows), sum(len(row["right"]) for row in rows)
    return "\n".join([*lines, "", f"{right} of {every} right, {sum(row['seconds'] for row in rows)} seconds."])


def main():
    parser = argparse.ArgumentParser(description="The same everyday wishes for every model, and what came out right")
    parser.add_argument("names", nargs="*", help=f"only these: {', '.join(TRIALS)}")
    parser.add_argument("--model", default=os.environ.get("AURORA_MODEL"))
    parser.add_argument("--keep", action="store_true", help="the modules stay, to look at them")
    args = parser.parse_args()
    if odd := set(args.names) - set(TRIALS):
        parser.error(f"There is no {', '.join(odd)}. There are: {', '.join(TRIALS)}")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.environ["AURORA_PREVIEW"] = "address"  # nobody sits there who looks at a page
    try:
        with agent.ollama(None) as host:
            model = agent.Model(args.model or agent.chosen(), host)
            model.check()
            model.stay, rows = -1, {name: tried(name, model, args.keep) for name in args.names or TRIALS}
    except Problem as err:
        print(f"  {err}")
        return 1
    text = table([row for some in rows.values() for row in some])
    try:
        before = json.loads(RESULTS.read_text("utf-8"))
    except (OSError, ValueError):
        before = []
    RESULTS.write_text(json.dumps([*before, {"when": datetime.datetime.now().isoformat(timespec="minutes"), "model": model.name, "results": rows}], ensure_ascii=False, indent=1), "utf-8")
    print(f"\n{model.name}\n\n{text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
