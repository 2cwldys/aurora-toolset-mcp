"""Somebody learns a movement: a sentence finds it among those of the library, or its moments are told one by one. It goes into a hak with ownmoves.py, and people of the module do it from then on"""
import re
from typing import NamedTuple

import doing
import gestures
import hakbox
import kindred
from nwn import gff
import living
import moves
import ownmoves
import puppet
import rhythm
import scenes
import skeletons
import stagecraft
from jobs import full_names
from module_check import load_gff, packed, variables_of, with_variables
from shelf import bench

BODY = "pmh0"  # the man whose measures all of them are made with. The game fits them to women, elves and dwarves
LIST = re.compile(r"\W*(?:list|help|(?:which|what)(?: movements| ones)?(?: are there| is there)?|all movements)?\W*", re.I)
ALL = re.compile(r"\W*(?:all|every one|everything)(?: of them)?\W*", re.I)
MOMENT = re.compile(r"(?:^|(?<=[\s,;.:]))(\d+(?:\.\d+)?)\s*(?:s(?:ec(?:onds?)?)?)?\s*:(?=\s)")  # "1.5: " begins the next moment of a movement
OUT = 0.04  # meters: farther from where it shall be a hand is told of
FAST = 1500  # degrees a second: nobody's joint is faster
THINGS = ((r"hammer", "nw_wblhl001", "Light Hammer"), (r"axe", "nw_waxbt001", "Battleaxe"), (r"staff|broom|shovel", "nw_wdbqs001", "Quarterstaff"))  # what the game has for what a movement needs
JOINTS = {f"{short}{bone}": f"the {side} {joint}" for short, side in (("l", "left"), ("r", "right")) for bone, joint in (("bicep_g", "shoulder"), ("forearm_g", "elbow"), ("hand_g", "wrist"), ("thigh_g", "hip"), ("shin_g", "knee"), ("foot_g", "ankle"))} | {
    "torso_g": "the back", "neck_g": "the neck", "head_g": "the head", "pelvis_g": "the hip"}
SO_FAR = {"work": "only bends over it", "sweep": "only bends down to the floor", "play": "only moves the arms"}  # what somebody does who does this in the game, see living.POSES
MAKER = "the maker of this module"
WHILE = 20.0  # seconds: a longer movement than this is not looked at picture by picture
MOST = 8  # who are shown side by side
RESTS = ("sit", "low", "sleep", "rest")


class Learned(NamedTuple):
    """One movement that is wished"""
    own: ownmoves.Own
    move: moves.Move
    checks: list
    acted: list = []  # [(time, puppet.Pose)]
    hits: tuple = ()
    shaft: bool = False  # whether both hands hold one thing


class Wish(NamedTuple):
    """learned: [Learned], text: the file with them, those: {area: [numbers of its people]} who do the last one, names: what they are called, more: {file: bytes} for those with other arms, see kindred.py"""
    learned: list
    text: str
    those: dict
    names: list
    said: list
    more: dict = {}


# ---- what is wished -------------------------------------------------------------------------------------------------------
def known():
    """What the library has, as an answer"""
    rows = [f"{name}: {sheet.long:g} s, {'again and again' if sheet.loops else 'once'}{f', with {sheet.holds}' if sheet.holds else ''}" for name, sheet in gestures.every().items()]
    return "\n".join([f"{len(rows)} movements that the game doesn't have:", *rows, "make_movement(\"hammers\", who=\"Borin\") lets Borin do it. \"slowly\", \"faster\" and \"with the left hand\" change it, \"all\" takes them all. "
                      "One of your own is told moment by moment, each with its second: make_movement(\"ponders 0: right hand at the chin, looks down 10 1.5: right hand at the brow\"). " + gestures.HOW + "."])


def sheets(what):
    """-> [(name, Sheet, pace, whether it is done with the other hand)]"""
    line, *moments = MOMENT.split(" ".join(str(what).split()))
    line = line.strip(" .!:;,")
    if moments:
        lines = [f"{time}: {pose.strip(' .;,')}" for time, pose in zip(moments[::2], moments[1::2])]
        name = " ".join(re.findall(r"[\w'-]+", line))[:40].lower().lstrip("0123456789 ")  # a number behind "move63" is how long it takes, see au_life.nss
        if not name:
            raise ValueError("What is it called? Say it in what. Nothing was changed.")
        return [(name, gestures.read(name, "\n".join([f"called: {re.escape(name)}", f"by: {MAKER}", f"long: {whole(lines)}", *lines])), 1.0, False)]
    if ALL.fullmatch(line):
        return [(name, sheet, 1.0, False) for name, sheet in gestures.every().items()]
    out = []
    for piece in filter(str.strip, re.split(r"\s*;\s*", line)):
        if not (sheet := gestures.meant(piece)):
            raise ValueError(f"Nothing here is called {piece!r}. There are: {', '.join(gestures.every())}. Or tell it moment by moment: \"ponders 0: right hand at the chin 1.5: right hand at the brow\". {gestures.HOW}. Nothing was changed.")
        pace, other = gestures.pace_of(piece), bool(re.search(gestures.LEFT, piece, re.I))
        out.append((" ".join([sheet.name, *(["slowly"] if pace < 1 else ["fast"] if pace > 1 else []), *(["left"] if other else [])]), sheet, pace, other))
    return out


def whole(lines):
    """How many seconds a movement takes that begins again and again: after the last moment it goes back to the first one, in as much time as the step before took. If it ends as it began, it is back already"""
    told = [(float(time), pose.strip()) for time, _, pose in (line.partition(":") for line in lines)]
    (first, start), (last, end) = told[0], told[-1]
    return last if len(told) > 2 and start == end else last + (last - told[-2][0] if len(told) > 1 else 2.0)


def worked_out(name, sheet, pace, other, place, bones):
    """-> Learned"""
    acted = [(time / pace, gestures.mirrored(pose) if other else pose) for time, pose in gestures.acted(sheet, bones)]
    own = ownmoves.Own(place, name, round(sheet.long / pace, 2), sheet.loops, other_hand(sheet.holds) if other else sheet.holds)
    hits = tuple(time / pace for time in sheet.hits)
    move, short = rhythm.movement(own.node, bones, acted, own.long, own.loops, hits)
    wrong = judged(bones, move, short, sheet.by == MAKER) + (looked_at(bones, sheet, acted, own, hits) if sheet.by == MAKER and own.long <= WHILE else [])
    return Learned(own, move, [f"CHECK {name}: {one}" for one in wrong], acted, hits, sheet.shaft)


def looked_at(bones, sheet, acted, own, hits):
    """What everybody would see of a movement that somebody has made up. Those of the library have been looked at"""
    found = stagecraft.faults(puppet.Body(bones), rhythm.poses(acted, own.long, own.loops, hits), own.long, own.loops, sheet.shaft)
    return [f"{what}{much_of(what, much)}" for what, much in found.items() if "beside its place" not in what]  # that a hand can't reach so far is told already


def much_of(what, much):
    return f", by {much:.0f} degrees at the worst moment" if "bends" in what else "" if "jumps" in what else f", {much * 100:.0f} cm at the worst moment"


def other_hand(words):
    """What belongs into which hand, for somebody who does it with the other one"""
    return re.sub(r"\b(left|right)\b", lambda hit: {"left": "right", "right": "left"}[hit[1]], words)


def judged(bones, move, short, own=True):
    """What nobody could do, or what would look wrong. own: told by the user. The blow of our smith is as quick as it should be"""
    out = [f"the {limb} can't reach so far, {far * 100:.0f} cm are missing. Bring its goal closer, or bend the back" for limb, far in sorted(short.items()) if far > OUT]
    seen = moves.measured(bones, move)
    if min(seen["low"]) < -0.08:
        out.append(f"something is {-min(seen['low']):.2f} m deep in the ground")
    if min(seen["low"]) > 0.08:
        out.append(f"the feet never stand on the ground, but {min(seen['low']):.2f} m above it")
    speed, joint, at = seen["fastest"]
    if own and speed > FAST:
        out.append(f"{JOINTS.get(joint, joint)} jerks at {at:.2f} s. Give it more time")
    return out


def meant(who):
    """{area: [numbers in its Creature List]}, [names] of those who are called so in the module"""
    own, those, names = bench.own_files(), {}, []
    for one in filter(None, (part.strip(" .") for part in re.split(r"[,;]\s*(?:and\s+)?|\s+and\s+", str(who)))):
        found = False
        for file in sorted(own):
            if file.endswith(".git") and f"{file[:-4]}.are" in own:
                root = load_gff(own[file])[0]
                if hits := living.those_called(root, one, own):
                    those.setdefault(file[:-4], []).extend(n for n in hits if n not in those.get(file[:-4], ()))
                    names += [next(iter(full_names(root["Creature List"][n])), "") or str(root["Creature List"][n].get("Tag", "")) for n in hits]
                    found = True
        if not found:
            raise ValueError(f"Nobody in this module is called {one!r}. Nothing was changed.")
    return those, list(dict.fromkeys(names))


def planned(what, who="", hak="my_things"):
    """-> Wish"""
    haks, (what, hands) = [str(hak).lower().removesuffix(".hak"), *bench.module_haks()], kindred.asked(str(what))
    bones, text, learned = skeletons.skeleton(BODY)[0], ownmoves.text(haks), []
    for name, sheet, pace, other in sheets(what):
        one = worked_out(name, sheet, pace, other, ownmoves.free(text, name), bones)
        text = ownmoves.joined(text, one.own, one.move)
        learned.append(one)
    more, told_more = kindred.shafts(learned, hands, haks, puppet.Body(bones))
    those, names = meant(who) if str(who).strip() else ({}, [])
    own, notes = bench.own_files() if those else {}, []
    for area, numbers in those.items():
        root = load_gff(own[f"{area}.git"])[0]
        points = [str(one.get("Tag", "")) for one in root.get("WaypointList", ())]
        notes += [line for n in numbers for line in hindered(area, root["Creature List"][n], points, learned[-1].own)]
    return Wish(learned, text, those, names, notes + told_more, more)


def busy(files, wish):
    """The areas with the people who do the last movement from now on -> {file: bytes}"""
    own, out = wish.learned[-1].own, {}
    for area, numbers in wish.those.items():
        root, kind = load_gff(files[f"{area}.git"])
        for n in numbers:
            entry = root["Creature List"][n]
            life = doing.applied(str(entry.get("Tag", "")), own.does, before=entry)
            away = {"AU_AT": None, "AU_UP": None} if str(variables_of(entry).get("AU_DO")) in RESTS else {}  # who sat or lay gets up
            with_variables(entry, life.variables | away)
            for field, script in life.scripts.items():
                entry[field] = gff.ResRef(script)
        out[f"{area}.git"] = packed(root, kind)
    return out


def hindered(area, entry, points, own):
    """What keeps somebody from it, or makes it look silly"""
    tag, name = str(entry.get("Tag", "")), next(iter(full_names(entry)), "")
    out = empty_handed(area, entry, own)
    if any(re.fullmatch(rf"W[PN]_{re.escape(tag)}_\d+", point, re.I) for point in points):
        out.append(f"CHECK {name} walks a round here, and that goes before. build_into with \"{name} stands\" ends it.")
    return out


def missing(entry, own):
    """(the hand that is empty and should hold something, what the game has for it), or two times "" """
    hand = "left" if own.holds.partition(",")[0].endswith("left hand") else "right"
    slot = scenes.doll.LEFT if hand == "left" else scenes.doll.RIGHT
    if not own.holds or any(one.struct_id == slot for one in entry.get("Equip_ItemList", ())):
        return "", ""
    return hand, next((called for word, _, called in THINGS if re.search(word, own.holds)), "")


def empty_handed(area, entry, own):
    """What to say if somebody has nothing in the hand for a movement that needs something there"""
    hand, fits = missing(entry, own)
    if not hand:
        return []
    return [f"CHECK {next(iter(full_names(entry)), '')} has nothing in the {hand} hand, and this needs {own.holds}."
            + (f' set_properties("{area} > {entry.get("Tag", "")}", wears=["{hand} hand: {fits}"]) gives them one of the game.' if fits else "")]


def better(do, words, name):
    """living.BETTER: what the game shows of somebody who hammers, sweeps or plays the lute, and how it becomes real. Said once they are there, for nobody asks for what they don't know of"""
    sheet = gestures.meant(words)
    return f'So far {name} {SO_FAR[do]}, for the game has no more. make_movement("{sheet.name}", who="{name}") is the real movement.' if sheet and sheet.life == do and do in SO_FAR else ""


# ---- chosen from a list in our own toolset, see chores.py ------------------------------------------------------------------
TITLES = {"chop": "Chop wood", "crossed": "Stand with crossed arms", "dig": "Dig", "drink": "Drink standing up", "drum": "Play the drum", "fiddle": "Play the fiddle", "fish": "Fish", "flute": "Play the flute",
          "hammer": "Hammer", "knead": "Knead dough", "kneel": "Kneel on one knee", "lute": "Play the lute", "point": "Point at something", "read": "Read standing up", "rock": "Rock a child", "saw": "Saw",
          "scrub": "Scrub", "stir": "Stir in a pot", "sweep": "Sweep the floor", "think": "Think, a hand at the chin", "warm": "Warm their hands", "wash": "Wash clothes", "wave": "Wave", "weep": "Weep", "write": "Write"}
MARK = "own:"  # how such an answer begins


def rows(fields, haks):
    """chores.MORE: what goes on again and again, for everybody with the body of a player"""
    try:
        table = hakbox.read_table("appearance", haks)[0]
        look = dict(zip(table.columns, table.rows[int(fields.get("Appearance_Type", 6))]))
    except (ValueError, KeyError, IndexError, OSError):  # a row that no table has: the settings say so, and this list isn't the place for it
        look = {}
    if scenes.doll.is_whole(look):
        return []
    return sorted(((f"{MARK}{name}", TITLES[name] + (f" ({sheet.holds})" if sheet.holds else ""), "Movements that this toolset brings along") for name, sheet in gestures.every().items() if sheet.loops), key=lambda row: row[1])


def base(answer):
    """The word of doing.py by which they get their place, before they learn it"""
    sheet = gestures.every().get(answer.removeprefix(MARK)) if answer.startswith(MARK) else None
    return sheet and (sheet.life or "stand")


def calls(answer, who, one, gives):
    """The calls for it. gives: whether they get something of the game into an empty hand"""
    name = answer.removeprefix(MARK)
    sheet = gestures.every()[name]
    hand, fits = missing(one.fields, sheet)
    return ([{"tool": "set_properties", "what": f"{one.area} > {one.kind}/{one.number}", "values": {}, "wears": [f"{hand} hand: {fits}"]}] if gives and fits else []) + [{"tool": "make_movement", "what": name, "who": who}]


def told(wish):
    """What there is now, and how one uses it"""
    last, many = wish.learned[-1].own, len(wish.learned)
    lines = [f"{one.own.name}: {one.own.long:g} s, {'again and again' if one.own.loops else 'once'}{f', with {one.own.holds}' if one.own.holds else ''}. In a script: ActionPlayAnimation({one.own.number}, 1.0, {10 if one.own.loops else one.own.long:.1f})" for one in wish.learned]
    if wish.names:
        lines.append(f"{', '.join(wish.names)} {'do' if len(wish.names) > 1 else 'does'} it from now on{'' if last.loops else ', now and then'}.")
    else:
        lines.append(f"Nobody does {'them' if many > 1 else 'it'} yet: say who, such as who=\"the smith\".")
    return lines + wish.said + [check for one in wish.learned for check in one.checks]


def given(what, who, hak):
    if not str(who).strip() and LIST.fullmatch(str(what)):
        return known()
    if kindred.AWAY.fullmatch(str(what)):
        return "\n".join(one_hand_again(hak))
    wish = planned(what, who, hak)
    files = {ownmoves.FILE: wish.text.encode("latin-1", "replace")} | wish.more
    text = bench.brought_in(hak, files)
    said = told(wish)
    if wish.those:
        work = bench.jobs()
        plan = work.plan()
        plan.drv.check.kept |= busy(plan.drv.check.kept, wish) | doing.script_files(["au_life"])
        work.brought(plan)
    return "\n".join([*said, *([text] if text else [])])


def one_hand_again(hak):
    """Takes the files of kindred.py out of the hak -> [what to say]"""
    back, gone = kindred.taken_out(hak)
    if not back and not gone:
        return [f"{hak} has no file for both hands on the shaft, so there is nothing to take out."]
    common = kindred.find_in([hak], ownmoves.FILE)
    shown = bench.trying() is not None  # nothing is written, and whoever looks finds them as they will be
    files = ({ownmoves.FILE: common} if common and not shown else {}) | back
    text = bench.brought_in(hak, back | gone if shown else files or dict([*gone.items()][:1]), meanwhile=lambda module: out_of(hak, gone))
    if not shown:
        out_of(hak, gone)  # if no module is open, nobody has done it meanwhile
    return [*([f"Out of {hak} went {', '.join(gone)}. Those people use the one of the game or of another hak again."] if gone else []), *([f"As before in {hak}: {', '.join(back)}."] if back else []),
            "The movements stay, and everybody does them as they were worked out for a man.", *([text] if text else [])]


def out_of(hak, gone):
    path = hakbox.hak_path(hak)
    if there := [file for file in gone if path.exists() and file in hakbox.files_of(path, missing=())]:
        hakbox.write(hak, {}, there, bench.data / "backups")


def seen(what, who="", hak="my_things"):
    """shelf.Tool.sees: whoever does it, or somebody of the game for each of them"""
    if kindred.AWAY.fullmatch(str(what)):
        return seen_again(what, hak)
    wish = planned(what, who, hak)
    on, last = bench.stage_for({ownmoves.FILE: wish.text.encode("latin-1", "replace")} | wish.more, None, hak), wish.learned[-1].own
    if wish.those:
        own = bench.own_files()
        entries = [load_gff(own[f"{area}.git"])[0]["Creature List"][n] for area, numbers in wish.those.items() for n in numbers][:MOST]
        pieces = [on.creature(entry, next(iter(full_names(entry)), ""), [last.node], start=last.node) for entry in entries]
    elif wish.more:  # one of each kind of people for whom it is new
        shafts = [one.own for one in wish.learned if one.shaft]
        pieces = [on.creature(actor(own, on, body), f"{own.name}, {kindred.BODIES[body]}", [own.node], start=own.node) for own in shafts for body in shown_for(wish.more)][:MOST]
    else:
        pieces = [on.creature(actor(one.own, on), one.own.name, [one.own.node], start=one.own.node) for one in wish.learned[:MOST]]
    title = f"{', '.join(wish.names[:3])}: {last.name}" if wish.names else ", ".join(one.own.name for one in wish.learned[:4]) + (f" and {len(wish.learned) - 4} more" if len(wish.learned) > 4 else "")
    said = told(wish) + ([f"The page shows {MOST} of them."] if len(wish.learned) > MOST and not wish.those else [])
    return on.together("make_movement", title, pieces, said=" ".join(str(what).split()), number=bench.next_preview()), title, said


def shown_for(files):
    """A body for each of these files: the one that differs most from the man"""
    return [body for file, body in zip(kindred.FILES, ("pfh0", "pmo0", "pfo0")) if file in files]


def seen_again(what, hak):
    """How they look when the files of kindred.py are out again"""
    back, gone = kindred.taken_out(hak)
    if not back and not gone:
        raise ValueError(f"{hak} has no file for both hands on the shaft, so there is nothing to take out. Nothing was changed.")
    names = {name for file in (*back, *gone) for name in kindred.added(kindred.find_in([hak], file)).names}
    on, some = bench.stage_for(back | gone, None, hak), [own for own in ownmoves.of_hak(hak).values() if own.node in names]
    pieces = [on.creature(actor(own, on, body), f"{own.name}, {kindred.BODIES[body]}", [own.node], start=own.node) for own in some for body in shown_for(back | gone)][:MOST]
    title, said = "Without the files for both hands on the shaft", [f"{', '.join((*back, *gone))}: as before again."]
    return on.together("make_movement", title, pieces, said=" ".join(str(what).split()), number=bench.next_preview()), title, said


def actor(own, on, body=BODY):
    """The fields of somebody who shows a movement, with the thing in the hand that it needs. body: which of the bodies of players"""
    left = own.holds.partition(",")[0].endswith("left hand")
    thing = next((code for word, code, _ in THINGS if re.search(word, own.holds)), "")
    held = on.item(thing) if thing else None
    plain = on.item(scenes.CLOTHES)
    return {"Appearance_Type": kindred.APPEARANCE[body[2]], "Gender": int(body[1] == "f"), "Equip_ItemList": [*([scenes.Worn(scenes.doll.CHEST, plain)] if plain else []), *([scenes.Worn(scenes.doll.LEFT if left else scenes.doll.RIGHT, held)] if held else [])]}
