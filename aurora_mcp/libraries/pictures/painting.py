"""Pictures of how something could look, before it is made: the painter of this computer (local_agent/pictures.py) paints some from the user's words, they take one on the preview page, and the agent models
after it. Only for a user who turned image help on. Nothing of what they say leaves this computer: only the painter itself is fetched, once, after their yes"""
import json
import re
import shutil
import sys
import threading
import time
from pathlib import Path

import allowed
import glimpse
import progress
import settings
import turns
import wording
from PIL import Image
from shelf import bench

ROOT = Path(__file__).resolve().parents[3]
SETTING, UPDATES, NET = "image help", "image updates", "painter"
MANY, MOST, KEPT = 3, 4, 60   # pictures for one wish, at most so many, and so many of those that were taken are kept
FAST = "sculpt make_thing make_placeable make_armor make_item make_monster make_tileset build_into"  # what gets a look of its own
WORDS = {"sculpt": "name", "make_thing": "what", "make_placeable": "name", "make_armor": "name", "make_item": "name", "make_monster": "name", "build_into": "name"}  # where the wish stands in what they get
OFF = ("The user has turned image help off, so nothing was painted. Go on without a picture, and don't ask for it again. They can turn it on whenever they like: with the switch Image help on the preview page, "
       "or they tell you, then prefer(\"image help\", \"on\").")
ASK = ("Nothing was painted: image help is off until the user turns it on. Ask them once, in your own words, whether pictures shall be painted first, on their own computer{size}. "
       "After their yes: prefer(\"image help\", \"on\"), then call this again. After a no go on without.")


def painter():
    """local_agent/pictures.py. It is only opened when it is needed: most talks never do"""
    if (folder := str(ROOT / "local_agent")) not in sys.path:
        sys.path.append(folder)
    import pictures
    return pictures


def home():
    return bench.data / "imagined"


# ---- the offer on the preview page ------------------------------------------------------------------------------------
def size_of_it():
    """", which needs 7.2 GB from ... once", or "" if the painter is here"""
    pictures = painter()
    if pictures.installed() or not (size := pictures.advised()):
        return ""
    return f"{pictures.to_download(size) / pictures.GB:.1f} GB from github.com and huggingface.co"


def fits(tool, given):
    """shelf.Offer.fits: what the card on the page says"""
    if tool not in FAST.split() or turns.game():
        return ""
    pictures = painter()
    if not (pictures.installed() or pictures.advised()):  # without such a graphics card one picture takes many minutes
        return ""
    what = " ".join(str(given.get(WORDS.get(tool, "")) or "").split("\n")[0].split())[:80]
    size = size_of_it()
    return (f"Some pictures of {f'“{what}”' if what else 'it'} could be painted first, on your own computer. You take the one you like, and your agent builds after it."
            + (f" For the first time it fetches the painter: {size}. It looks there once a week for a newer one." if size else ""))


def then(tool, given):
    """shelf.Offer.then: they said yes on the page. If the card named what is fetched for it, that was allowed, too"""
    what = " ".join(str(given.get(WORDS.get(tool, "")) or "").split())
    if tool and size_of_it():
        allowed.go_online(NET, True)
    return (f"The user has turned image help on. Before something gets a look of its own, call imagine with their words for it first{f', now with {what!r}' if what else ''}. "
            "They take one of the pictures, and you build after it.")


def wants_it(given):
    """Whether this call would fetch the painter: then the user is asked for that first"""
    return bool(settings.of(SETTING) == "on" and not given.get("take") and str(given.get("what") or "").strip() and not painter().installed() and painter().advised())


# ---- the painter comes to this computer, and stays up to date -----------------------------------------------------------
class Fetching:
    """The painter is fetched beside the talk: that takes some minutes, and nobody has to wait for it"""
    def __init__(self, size):
        self.whole, self.trouble, self.name, self.done, self.over = painter().to_download(size), "", "", 0, False
        self.before, self.began = 0, time.monotonic()
        threading.Thread(target=self.run, args=(size,), daemon=True).start()

    def run(self, size):
        try:
            painter().install(size, self.tells)
        except Exception as err:
            self.trouble = str(err)
        self.over = True

    def tells(self, name, done, size, *words):
        if name != self.name:
            self.before, self.name = self.before + self.done, name
        self.done = done

    def told(self):
        now = self.before + self.done
        return f"{now / 1e9:.1f} of {self.whole / 1e9:.1f} GB"


fetching = None  # the one that runs in this talk


def fetched():
    """The painter is here -> "", or what to say meanwhile"""
    global fetching
    pictures = painter()
    if pictures.installed():
        fetching = None
        return ""
    if fetching and fetching.over:
        trouble, fetching = fetching.trouble, None
        if trouble:
            return f"The painter could not be fetched: {trouble}"
    if not fetching:
        if not (size := pictures.which() or pictures.advised()):
            return "This computer has no graphics card with at least 4 GB of memory of its own. Without one a picture takes many minutes, so nothing is painted here. Go on without."
        allowed.online(NET)
        pictures.engine.room(pictures.to_download(size) / pictures.GB * 1.1, pictures.HOME.parent)
        fetching = Fetching(size)
    until = time.monotonic() + 20
    while time.monotonic() < until and not fetching.over:
        progress.say(f"Fetches the painter: {fetching.told()}")
        time.sleep(0.5)
    return fetched() if fetching.over else f"The painter is being fetched, {fetching.told()} so far. That goes on by itself: tell the user, go on with something else, and call this again in a few minutes."


renewing = None


def renewed():
    """Once a week it looks for a newer painter, tries it beside the old one, and only takes it if it paints as well. That goes on beside the talk"""
    global renewing
    pictures = painter()
    if settings.of(UPDATES) != "on" or renewing and renewing.is_alive() or not pictures.is_due() or not allowed.may_go_online(NET):
        return
    renewing = threading.Thread(target=lambda: news.append(pictures.renew(lambda words: None)), daemon=True)
    renewing.start()


news = []


def told_news():
    """shelf.NEWS: a newer painter was found and taken, or was no good"""
    return " ".join(news.pop(0) for _ in range(len(news)) if news) if any("is now" in one or "no good" in one for one in news) else ""


# ---- painting and taking ------------------------------------------------------------------------------------------------
def last():
    try:
        return json.loads((home() / "last.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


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


def taken(number):
    """The user has taken one of the last pictures -> [what the agent builds after, the picture]"""
    was = last()
    files = [Path(file) for file in was.get("files", ())]
    if not 1 <= number <= len(files) or not files[number - 1].is_file():
        raise ValueError(f"There is no picture {number}. " + (f"The last ones are 1 to {len(files)}, of {was['what']!r}." if files else "None was painted yet: call this with the user's words first."))
    path = home() / f"{named(was['what'])}.png"
    shutil.copyfile(files[number - 1], path)
    for old in sorted(home().glob("*.png"), key=lambda file: -file.stat().st_mtime)[KEPT:]:
        old.unlink(missing_ok=True)
    kind = wording.kind_of(was["what"])
    with Image.open(path) as file:
        shown = file.convert("RGB")
    lines = [f"The user's picture of {was['what']!r}: {path}", *(f"- {line}" for line in glimpse.seen(shown))]
    lines.append(f"Look at it for: {kind.parts}." if kind.parts else "")
    lines.append(f"Now build after it, with guide(\"pictures\"): first the largest shape with these proportions, then the parts, then the colors. Name in the words for make_thing or sculpt what the picture shows and {was['what']!r} doesn't say. "
                 "Then show both, and say what differs.")
    return ["\n".join(filter(None, lines)), shown.resize((shown.width * 640 // max(shown.size), shown.height * 640 // max(shown.size)))]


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
    words = wording.asked_for(what, place, different, bool(by))
    progress.say(f"Paints {many} picture{'s' * (many != 1)} of {what}")
    files = painter().paint(words, folder, many=many, like=by, shape=wording.kind_of(what).shape)
    if not files:
        raise ValueError("The painter gave only empty pictures. Say it in other words, or go on without a picture.")
    (home() / "last.json").write_text(json.dumps({"what": what, "words": words, "files": [str(file) for file in files], "like": like, "place": place}, ensure_ascii=False), "utf-8")
    return files


def goes_on():
    """"" if the user wants pictures and the painter is here, or what to say instead"""
    choice = settings.of(SETTING)
    if choice == "off":
        return OFF
    if choice != "on":
        size = size_of_it()
        return ASK.replace("{size}", f". The painter for that is fetched once: {size}" if size else "")
    return fetched()


def imagined(what, like="", place="", different="", many=MANY, take=0):
    """The tool -> [what to say, a picture or none]"""
    what = " ".join(what.split())
    if take:
        return taken(take)
    if not what:
        raise ValueError("Say what, in the user's own words: \"a dwarven war hammer with glowing runes\", \"the gate of a ruined elven city\"")
    if why := wording.refused(f"{what} {different}"):
        raise ValueError(why)
    if why := goes_on():
        return [why]
    quick = bench.hurried()
    many = 1 if quick else max(1, min(MOST, many or MANY))
    told = ""
    for _ in range(3):  # they may ask for others a few times within one call
        files = painted(what, like, place, different, many)
        renewed()
        if quick:
            return taken(1)
        rows = [(Image.open(file), "") for file in files]
        choice, told = bench.choose(what[:1].upper() + what[1:], rows, "imagine(take={})", more="Paint others", said="Which one comes closest? Your agent builds after the one you take. Or write below what shall be different.")
        if choice.isdigit():
            return taken(int(choice))
        if choice != "more":
            break
    return ["\n".join(filter(None, [f"{len(files)} pictures of {what!r} are painted. {told or 'The user sees them on the preview page.'}",
                                    "They have not taken one yet. Ask which one comes closest, and what shall be different. Then imagine(take=NUMBER), or the same call again with different=\"their words\"."])), sheet(files)]
