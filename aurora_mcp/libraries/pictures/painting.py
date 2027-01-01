"""Pictures of how something could look, before it is made: the painter of this computer (tools/extra_pictures.py) paints some from the user's words, they take one on the preview page, and the agent models
after it. Only for a user who turned image help on. Nothing of what they say leaves this computer: only the painter itself is fetched, once, after their yes"""
import concurrent.futures
import contextlib
import itertools
import json
import math
import os
import re
import shutil
import threading
import time
from pathlib import Path

import allowed
import backdrop
import fetching
import glimpse
import progress
import reshaped
import settings
import surfaces
import turns
import wording
from PIL import Image, PngImagePlugin
from shelf import bench

SETTING, UPDATES, NET = "image help", "image updates", "painter"
PAINTER = fetching.Fetched("pictures", NET, UPDATES)
ROUNDS = []  # what was painted since this program began
FIRST = threading.Lock()  # of two calls with the same wish at the same moment only one paints
READY = {}  # {(what, place): a Future of its files and what the painter was told}: begun before its turn came, see ahead
NUMBERS = itertools.count(1)
MANY, MOST, KEPT = 3, 4, 60   # pictures for one wish, at most so many, and so many of those that were taken are kept
GROWN, SHORT, LONG = "times as large, times as long", 0.6, 1.5  # what a picture's file says of the thing on it, see keep, and the limits for both: a hand has to hold it
AT_ONCE, STRONGER = 12, 1.6  # so many rounds within one call. Who says "bigger", and not "twice as big", sees it twice: as usual, and so much stronger
SEEN = (".png", ".jpg", ".jpeg", ".webp", ".bmp")
FAST = "sculpt make_thing make_placeable make_armor make_item make_monster make_tileset build_into"  # what gets a look of its own
WORDS = {"sculpt": "name", "make_thing": "what", "make_placeable": "name", "make_armor": "name", "make_item": "name", "make_monster": "name", "build_into": "name"}  # where the wish stands in what they get
OFF = ("The user has turned image help off, so nothing was painted. Go on without a picture, and don't ask for it again. They can turn it on whenever they like: with the switch Image help on the preview page, "
       "or they tell you, then prefer(\"image help\", \"on\").")
ASK = ("Nothing was painted: image help is off until the user turns it on. Ask them once, in your own words, whether pictures shall be painted first, on their own computer{size}. "
       "After their yes: prefer(\"image help\", \"on\"), then call this again. After a no go on without.")


def home():
    return bench.data / "imagined"


# ---- the offer on the preview page ------------------------------------------------------------------------------------
def fits(tool, given):
    """shelf.Offer.fits: what the card on the page says"""
    if tool not in FAST.split() or turns.game():
        return ""
    if PAINTER.it.unfit():  # without such a graphics card one picture takes many minutes
        return ""
    if any(re.search(rf"\w(?:{'|'.join(map(re.escape, SEEN))})\b", text, re.I) for text in allowed.texts_in(given)):  # they brought a picture of their own
        return ""
    what = " ".join(str(given.get(WORDS.get(tool, "")) or "").split("\n")[0].split())[:80]
    size = PAINTER.costs()
    return (f"Some pictures of {f'“{what}”' if what else 'it'} could be painted first, on your own computer. You take the one you like, and your agent builds after it."
            + (f" For the first time it fetches the painter: {size}. It looks there once a week for a newer one." if size else ""))


def then(tool, given):
    """shelf.Offer.then: they said yes on the page. If the card named what is fetched for it, that was allowed, too"""
    what = " ".join(str(given.get(WORDS.get(tool, "")) or "").split())
    if tool and PAINTER.lacks():
        allowed.go_online(NET, True)
    return (f"The user has turned image help on. Before something gets a look of its own, call imagine with their words for it first{f', now with {what!r}' if what else ''}. "
            "They take one of the pictures, and you build after it.")


def wants_it(given):
    """Whether this call would fetch the painter: then the user is asked for that first"""
    return bool(settings.of(SETTING) == "on" and not given.get("take") and str(given.get("what") or "").strip() and PAINTER.lacks())


# ---- painting and taking ------------------------------------------------------------------------------------------------
def last():
    try:
        return json.loads((home() / "last.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def chosen():
    """The picture that the user took last: {"what": their words for it, "file": where it is, "used": whether something was made after it}, or {}"""
    try:
        return json.loads((home() / "taken.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def used(file):
    """Something was made after this picture"""
    if (was := chosen()) and Path(was["file"]) == Path(file) and not was.get("used"):
        (home() / "taken.json").write_text(json.dumps({**was, "used": True}, ensure_ascii=False), "utf-8")


def named(what):
    return re.sub(r"[^a-z0-9]+", "_", what.lower()).strip("_")[:40].strip("_") or "picture"


def sheet(files):
    """All of them side by side, with their numbers, for an agent that sees pictures"""
    from PIL import ImageDraw, ImageFont
    shots = [Image.open(file).convert("RGB") for file in files]
    high = 420
    shots = [shot.resize((round(shot.width * high / shot.height), high), Image.Resampling.LANCZOS) for shot in shots]
    page = Image.new("RGB", (sum(shot.width + 8 for shot in shots) - 8, high + 34), "#20242e")
    draw, at = ImageDraw.Draw(page), 0
    for n, shot in enumerate(shots, 1):
        page.paste(shot, (at, 34))
        draw.text((at + 8, 4), str(n), fill="#f5d995", font=ImageFont.load_default(24))
        at += shot.width + 8
    return page


def told_of(was):
    """What they wanted, and what they had changed since: 'a war hammer with blue runes', changed: "the runes glow red" """
    return f"{was['what']!r}" + (f", changed as they wanted it: {'; '.join(was['changes'])!r}" if was.get("changes") else "")


def picture_of(number, was):
    """The file of one of the last pictures"""
    files = [Path(file) for file in was.get("files", ())]
    if not 1 <= number <= len(files) or not files[number - 1].is_file():
        raise ValueError(f"There is no picture {number}. " + (f"The last ones are 1 to {len(files)}, of {was['what']!r}." if files else "None was painted yet: call this with the user's words first."))
    return files[number - 1]


def taken(number):
    """The user has taken one of the last pictures -> [what the agent builds after, the picture]"""
    was = last()
    file, path = picture_of(number, was), home() / f"{named(was['what'])}.png"
    shutil.copyfile(file, path)
    (home() / "taken.json").write_text(json.dumps({"what": was["what"], "file": str(path), "changes": was.get("changes", [])}, ensure_ascii=False), "utf-8")
    for old in sorted(home().glob("*.png"), key=lambda file: -file.stat().st_mtime)[KEPT:]:
        old.unlink(missing_ok=True)
    kind = wording.kind_of(was["what"])
    with Image.open(path) as one:
        shown = one.convert("RGB")
    lines = [f"The user's picture of {told_of(was)}: {path}", *(f"- {line}" for line in glimpse.seen(shown))]
    if kind.name == "surface":
        lines = [lines[0], f"It goes on at its edges, and one of it covers {wording.METERS} x {wording.METERS} m. With large bright shapes, such as lava, it is laid out over {2 * wording.METERS} m by itself.",
                 f"Now lay it: make_tileset(design={{.., \"textures\": {{\"{'floor' if wording.on_ground(was['what']) else 'wall'}\": {json.dumps(str(path))}}}}}) for a new tileset, or as the \"texture\" of a road or of another ground in it. "
                 f"In one that is there: change_tileset(base, hak, pictures={{\"a picture that describe_tileset names\": {json.dumps(str(path))}}}). Then show a place with it, and say what differs."]
    elif wording.carved_as(was["what"]):
        words = was["what"].replace('"', "'")
        lines.append(f"Now make_thing([\"{words}\"]): it builds this weapon or shield after this very picture by itself, with its outline, its proportions and its paint. Then look at both side by side and say what differs. "
                     "Bigger, longer, thicker is one more call about the thing. Other colors or parts: imagine(take=, different=) again.")
    else:
        lines.append(f"Look at it for: {kind.parts}." if kind.parts else "")
        lines.append(f"Now build after it, with guide(\"pictures\"): first the largest shape with these proportions, then the parts, then the colors. Name in the words for make_thing or sculpt what the picture shows and {was['what']!r} doesn't say. "
                     "Then show both, and say what differs.")
    return ["\n".join(filter(None, lines)), shown.resize((shown.width * 640 // max(shown.size), shown.height * 640 // max(shown.size)))]


def seen_of(file):
    """The picture, and its file is free again"""
    with Image.open(file) as one:
        return one.copy()


def finished(files, ground, grown=(1.0, 1.0)):
    """What the painter gave, with a see-through ground. One that isn't there is left as it was painted: then carved.py looks for the outline itself"""
    for file in files if ground else ():
        with Image.open(file) as one:
            alone = backdrop.cleared(one, ground) or one.copy()
        keep(alone, file, grown)
    return files


def laid(files, what):
    """A surface goes on beside itself. What the painter gave as one that does already stays as it is"""
    for file in files if wording.is_surface(what) else ():
        surfaces.finished(seen_of(file), wording.on_ground(what), calm=True).picture.save(file)
    return files


def shown(file, what):
    """What the user sees of it: a thing as it was painted, a surface as it will lie there, three times three"""
    if not wording.is_surface(what):
        return seen_of(file)
    done = surfaces.finished(seen_of(file), ground := wording.on_ground(what), meters=None)
    return surfaces.shown(done.picture, ground, 3, 256, meters=done.meters)


def keep(picture, file, grown=(1.0, 1.0)):
    """A picture shows a dagger as large as a spear. So its file also says what the thing on it became since it was painted first: (how many times as large all of it, how many times as long by "a longer blade")"""
    says = PngImagePlugin.PngInfo()
    says.add_text(GROWN, " ".join(f"{max(SHORT, min(LONG, much)):.3f}" for much in grown))
    picture.save(file, "PNG", pnginfo=says)


def grown_of(file):
    """(how many times as large as its kind usually is the thing on this picture shall be, how many times as long because one part of it is longer)"""
    with contextlib.suppress(OSError, ValueError), Image.open(file) as one:
        whole, longer = (max(SHORT, min(LONG, float(much))) for much in one.info.get(GROWN, "1 1").split())
        return whole, longer
    return 1.0, 1.0


def caption(file, what, before=False):
    """What stands below a picture of a round"""
    much = max(SHORT, min(LONG, math.prod(grown_of(file))))
    return ". ".join(filter(None, ["As it was" * before, f"{much:.1f} times as {'high' if wording.carved_as(what) == 'shield' else 'long'} as usual" if abs(much - 1) >= 0.05 else ""]))


def ground_of(words, what):
    """The ground for a weapon, a shield or the front of a house, whose outline has to be exact, or None"""
    return backdrop.ground_for(words) if wording.kind_of(what).name in ("weapon", "shield", "front") else None


def kept_round(what, files, **more):
    ROUNDS.append(what)
    (home() / "last.json").write_text(json.dumps({"what": what, "files": [str(file) for file in files], **more}, ensure_ascii=False), "utf-8")
    return files


def painted(what, like, place, different, many):
    """One round -> its files. What was painted is kept until the next round"""
    folder = home() / "last"
    by = []
    if like.strip():
        if not (found := bench.likeness(like.strip())):
            raise ValueError(f"There is no picture and no model called {like!r}. like takes a file of the user's, an area of the open module, or the exact name of a thing, a creature or a model of the game: find_blueprints finds those.")
        (folder.parent).mkdir(parents=True, exist_ok=True)
        found[0].save(home() / "like.jpg", quality=95)
        by = [home() / "like.jpg"]
    shutil.rmtree(folder, ignore_errors=True)
    early = READY.pop((what, place), None) if (many, by, different) == (1, [], "") else None
    files, words = early.result() if early else ([], "")  # what went wrong with it is said here, at its own turn
    if files and all(file.is_file() for file in files):
        folder.mkdir(parents=True, exist_ok=True)
        files = [Path(shutil.move(file, folder / file.name)) for file in files]
    else:
        files, words = strokes(what, place, different, by, many, folder)
    return kept_round(what, files, words=words, like=like, place=place)


def strokes(what, place, different, by, many, folder):
    """The painter at work -> (the files in this folder, what it was told)"""
    ground = ground_of(f"{what} {different}", what)
    words = wording.asked_for(what, place, different, bool(by), backdrop.WORDS.format(ground.name) if ground else "")
    progress.say(f"Paints {many} picture{'s' * (many != 1)} of {what}")
    files = finished(PAINTER.it.paint(words, folder, many=many, like=by, shape=wording.kind_of(what).shape, repeats=wording.is_surface(what)), ground)
    if not files:
        raise ValueError("The painter gave only empty pictures. Say it in other words, or go on without a picture.")
    return laid(files, what), words


def ahead(what="", like="", place="", different="", take=0, **_):
    """In fast mode one picture is painted while the steps before it are done. Not after something in the module, for that may only come there with one of these steps.
    Each wish has its own folder: whoever is stopped in the middle and wishes for something else never gets the picture of before. The painter itself waits for its turn on the graphics card"""
    what = " ".join(what.split())
    if not what or like or different or take or settings.of(SETTING) != "on" or not PAINTER.it.installed() or turns.game() or wording.refused(what):
        return
    for old in (home() / "ahead").glob("*"):  # nobody came for it
        if time.time() - old.stat().st_mtime > 24 * 3600:
            shutil.rmtree(old, ignore_errors=True)
    with FIRST:
        had = READY.get((what, place))
        if had and not (had.done() and had.exception()):  # it is at work already, for a call that was stopped
            return
        READY[what, place] = its = concurrent.futures.Future()
    try:
        its.set_result(strokes(what, place, "", [], 1, home() / "ahead" / f"{os.getpid()}_{next(NUMBERS)}"))
    except Exception as err:
        its.set_exception(err)


def changed(base, what, different, many, changes=()):
    """The picture that they picked, as they want it now -> [the one before, the new ones]. Sizes are changed on the picture itself, for a painter keeps every outline that it sees. For another shape of a part
    the old one is taken out first. Colors, gems and ornaments are the painter's work"""
    before, (large, long) = seen_of(base), grown_of(base)
    folder, kind, many = home() / "last", wording.carved_as(what), max(1, min(MOST, many) - 1)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True, exist_ok=True)  # somebody may still look at one of them, then Windows keeps it
    was = folder / "picture_0.png"
    keep(before, was, (large, long))
    sizes, rest = reshaped.wished(different) if kind else ([], different)
    shaped, done, longer = reshaped.reshaped(before, kind, sizes) if sizes else (before, [], 1.0)
    whole = [size for size in sizes if reshaped.is_all(size)]  # "make it bigger": the picture stays as it is, and its file says it
    large_now = large * math.prod(size.much for size in whole)
    rest = ", ".join(filter(None, [rest, *(size.said for size in sizes if size not in done and size not in whole)]))
    if not rest:
        again = reshaped.reshaped(before, kind, done, STRONGER) if many > 1 and not any(size.exact for size in sizes) else None
        ways = [(shaped, (large_now, long * longer)), *([(again[0], (large * math.prod(size.much ** STRONGER for size in whole), long * again[2]))] if again else [])]
        files = [folder / f"picture_{n}.png" for n in range(1, len(ways) + 1)]
        for file, (one, grown) in zip(files, ways):
            keep(one, file, grown)
        return kept_round(what, [was, *files], changes=[*changes, different])
    part = reshaped.named(rest) if kind else ""
    bare = reshaped.without(shaped, kind, part) if part else None
    ground, files = ground_of(f"{what} {rest}", what), []
    progress.say(f"Changes the picture: {different}")
    for one, times in ((shaped, 0 if bare and (reshaped.other_shape(rest) or many == 1) else many - bool(bare)), (bare, 0 if not bare else many if reshaped.other_shape(rest) else 1)):
        if times:
            (backdrop.before(one, ground.color) if ground else one.convert("RGB")).save(home() / "like.png")
            words = wording.changed(what, rest, one is bare, *((backdrop.WORDS.format(ground.name), f"bright {ground.name}") if ground else ()))
            files += finished(PAINTER.it.paint(words, folder, many=times, like=[home() / "like.png"], shape=wording.kind_of(what).shape, repeats=wording.is_surface(what)), ground, (large_now, long * longer))
    if not files:
        raise ValueError("The painter gave only empty pictures. Say it in other words, or take the one before.")
    laid(files, what)
    return kept_round(what, [was, *files], changes=[*changes, different])


def goes_on():
    """"" if the user wants pictures and the painter is here, or what to say instead"""
    choice = settings.of(SETTING)
    if choice == "off":
        return OFF
    if choice != "on":
        size = PAINTER.costs()
        return ASK.replace("{size}", f". The painter for that is fetched once: {size}" if size else "")
    return PAINTER.meanwhile()


def imagined(what, like="", place="", different="", many=MANY, take=0):
    """The tool -> [what to say, a picture or none]"""
    what, different, was, base = " ".join(what.split()), " ".join(different.split()), last(), None
    if take and not different:
        return taken(take)
    if take:
        base = picture_of(take, was)
        what, changes = was["what"], was.get("changes", [])
    if not what:
        raise ValueError("Say what, in the user's own words: \"a dwarven war hammer with glowing runes\", \"the gate of a ruined elven city\"")
    if not take:
        changes = []
        if different and like.strip() and (own := allowed.file(like.strip())) and Path(own).suffix.lower() in SEEN:  # a picture of their own
            base = Path(own)
    if why := wording.refused(f"{what} {different}"):
        raise ValueError(why)
    if not (base and only_sizes(what, different)) and (why := goes_on()):  # a bigger head needs no painter
        return [why]
    quick = bench.hurried()
    many = 1 if quick else max(1, min(MOST, many or MANY))
    told = ""
    for _ in range(AT_ONCE):  # they go on until it is as they like it
        files = changed(base, what, different, 2 if quick else max(2, many), changes) if base else painted(what, like, place, different, many)
        changes = last().get("changes", [])
        PAINTER.keeps_up()
        if quick:
            return taken(len(files))
        rows = [(shown(file, what), caption(file, what, bool(base) and not n)) for n, file in enumerate(files)]
        said = (f"Changed: {different}. Take the one you like, or change one of them again." if base else
                "Take the one you like. Or change it: press Change this one and write what shall be different, as often as you want. Your agent builds after the one you take.")
        choice, told = bench.choose(what[:1].upper() + what[1:], rows, "imagine(take={})", more="Paint others", said=said, changes="different")
        number, _, words = choice.partition(": ")
        if number.isdigit() and not words:
            return taken(int(number))
        if not number:
            break
        if why := wording.refused(words):
            raise ValueError(why)
        base, different = (picture_of(int(number), last()), words) if number.isdigit() else (None, words or ("" if base else different))
        if not base:
            changes = []
        if why := "" if base and only_sizes(what, different) else goes_on():
            return [why]
    return ["\n".join(filter(None, [f"{len(files)} pictures of {told_of(last())} are there. {told or 'The user sees them on the preview page.'}",
                                    "They have not taken one yet. Ask which one comes closest, and what shall be different. Then imagine(take=NUMBER). Or imagine(take=NUMBER, different=\"their words\"): that very picture is changed, as often as they like. "
                                    "Or the same call again with different=\"their words\": others are painted."])), sheet(files)]


def only_sizes(what, different):
    """Whether this change needs no painter: "a bigger head and a longer handle" """
    kind = wording.carved_as(what)
    sizes, rest = reshaped.wished(different) if kind else ([], different)
    return bool(sizes) and not rest
