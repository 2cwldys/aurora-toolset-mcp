"""Pictures from words, so that everybody sees how something shall look before it is modeled. Our own copy of stable-diffusion.cpp, the program that paints, and of a picture model. Everything stays in the
folder pictures/ beside this file:

    pictures/program    the program, unpacked from its official release; nothing is installed into Windows
    pictures/models     the model, three files
    pictures/next       a newer program, while it is tried

    pictures.py --install [--yes]    says what it needs and how large that is, asks once, then downloads
    pictures.py --newer              looks for a newer program, tries it, and only takes it if it paints as well
    pictures.py --try "a tavern sign with a silver raven"
    pictures.py --remove [--yes]     asks once, then deletes all of it

It runs without a window, only while it paints, and talks to nobody: words and pictures stay on this computer. The graphics card holds one model at a time. Before it paints, the model of the local agent
leaves the card, and that comes back by itself with its next question. While a game runs it paints nothing."""
import argparse
import contextlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "aurora_mcp")]
import engine  # noqa: E402
import turns  # noqa: E402
from engine import GB, Problem  # noqa: E402
from PIL import Image, ImageStat  # noqa: E402

HOME = Path(os.environ.get("AURORA_PICTURES_HOME") or Path(__file__).resolve().parent / "pictures")  # several copies of the project can share one: the model is large
PINNED = json.loads(Path(__file__).with_name("pictures.json").read_text("utf-8"))
WEEK = 7 * 24 * 3600
SIDE = 1024  # of a square picture. The sides of others are changed so that they have about as many points
TRIAL = "a wooden barrel with iron bands, plain light gray background"


class NotThere(Problem):
    """The painter isn't on this computer yet"""


# ---- what is needed -------------------------------------------------------------------------------------------------------
def card():
    """(name, GB) of the graphics card that paints, or None"""
    return next(iter(engine.cards()), None)


def advised(memory=None):
    """Which size of the model suits the graphics card: "large", "small", or "" if it is too small for either"""
    memory = (card() or ("", 0))[1] if memory is None else memory
    return next((name for name, one in PINNED["model"]["sizes"].items() if memory >= one["from GB"] - 0.5), "")


def files(size):
    """The three files of the model -> {what it is for: (site, name, bytes, checksum)}"""
    model = PINNED["model"]
    each = {"painter": {**model["sizes"][size], "file": model["sizes"][size]["painter"]}, "reader": model["reader"], "finisher": model["finisher"]}
    out = {}
    for part, one in each.items():
        owner, name, revision, *folders, file = one["file"].split("/")
        out[part] = "/".join(("https://huggingface.co", owner, name, "resolve", revision, *folders, "")), file, one["size"], one["checksum"]
    return out


def release():
    """The program as its makers packed it for this system -> (site, name, bytes, checksum)"""
    program = PINNED["program"]
    one = program["win32" if sys.platform == "win32" else "linux"]
    return f"https://github.com/{program['repository']}/releases/download/{program['version']}/", one["file"], one["size"], one["checksum"]


def program(folder="program"):
    """The file that is run, or None"""
    return next(iter(sorted((HOME / folder).rglob("sd-cli.exe" if sys.platform == "win32" else "sd-cli"))), None)


def which():
    """The size of the model that is here whole, or \"\""""
    return next((size for size in PINNED["model"]["sizes"] if all((HOME / "models" / name).is_file() and (HOME / "models" / name).stat().st_size == large for _, name, large, _ in files(size).values())), "")


def installed():
    return bool(program() and which())


def to_download(size):
    """Bytes that are still missing"""
    return (0 if program() else release()[2]) + sum(large for _, name, large, _ in files(size).values() if not (HOME / "models" / name).is_file())


def told(size):
    """What it would download, for a person"""
    one, model = card(), PINNED["model"]
    return (f"{PINNED['program']['name']} ({PINNED['program']['license']}) and the picture model {model['name']} ({model['license']}), {to_download(size) / GB:.1f} GB in all, into {HOME}"
            + (f". It suits your {one[0]} with {one[1]:.0f} GB" if one else ""))


def install(size="", tells=None):
    """Gets what is missing. It goes on where an earlier try stopped, and each file is checked"""
    if not (size := size or which() or advised()):
        raise Problem("This needs a graphics card with at least 4 GB of memory of its own. Without one a single picture takes many minutes.")
    engine.room(to_download(size) / GB * 1.1, HOME.parent)
    if not program():
        site, name, large, checksum = release()
        unpacked(engine.download(name, large, checksum, site, HOME, tells), HOME / "program")
        noted(version=PINNED["program"]["version"], looked=time.time())
    (HOME / "models").mkdir(parents=True, exist_ok=True)
    for site, name, large, checksum in files(size).values():
        if not (HOME / "models" / name).is_file():
            engine.download(name, large, checksum, site, HOME, tells).replace(HOME / "models" / name)
    shutil.rmtree(HOME / "download", ignore_errors=True)


def unpacked(archive, folder):
    """Its files take the place of the folder only when all of them are there"""
    fresh = folder.with_name(folder.name + ".partial")
    shutil.rmtree(fresh, ignore_errors=True)
    with zipfile.ZipFile(archive) as packed:
        packed.extractall(fresh)
    if sys.platform != "win32":
        for file in fresh.rglob("sd-*"):
            file.chmod(0o755)
    shutil.rmtree(folder, ignore_errors=True)
    fresh.rename(folder)


def remove():
    """Deletes the program, the model and everything else of it -> GB freed"""
    size = sum(file.stat().st_size for file in HOME.rglob("*") if file.is_file()) / GB if HOME.exists() else 0
    if HOME.exists():
        try:
            shutil.rmtree(HOME)
        except OSError as err:
            raise Problem(f"Not everything could be deleted. Wait until no picture is painted and run this again. ({err})") from err
    return size


def notes():
    try:
        return json.loads((HOME / "notes.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def noted(**what):
    HOME.mkdir(parents=True, exist_ok=True)
    (HOME / "notes.json").write_text(json.dumps(notes() | what, indent=1), "utf-8")


# ---- one model at a time on the graphics card -----------------------------------------------------------------------------
def language_model_rests():
    """The model of the local agent leaves the graphics card, once it has answered what it is just asked. It comes back with the next question -> the names of those that left"""
    left = []
    with contextlib.suppress(OSError, ValueError, KeyError):
        if host := engine.address():
            with urllib.request.urlopen(f"{host}/api/ps", timeout=5) as answer:
                there = [one["name"] for one in json.load(answer)["models"]]
            for name in there:
                asked = urllib.request.Request(f"{host}/api/generate", json.dumps({"model": name, "keep_alive": 0}).encode(), {"Content-Type": "application/json"})
                urllib.request.urlopen(asked, timeout=120).close()
                left.append(name)
    return left


def in_the_way():
    """Why nothing is painted now, or \"\""""
    return f"{game} is running, and a picture needs the whole graphics card. Try again when it is closed." if (game := turns.game()) else ""


# ---- painting -------------------------------------------------------------------------------------------------------------
def sides(shape):
    """"wide", "tall" or anything else for a square -> (width, height), about as many points for each"""
    return {"wide": (1216, 832), "tall": (832, 1216)}.get(shape, (SIDE, SIDE))


def command(words, into, many, like, shape, seed, folder="program", side=0, first=0):
    size, (wide, high) = which(), (side, side) if side else sides(shape)
    painter, reader, finisher = (HOME / "models" / name for _, name, *_ in files(size).values())
    return [str(program(folder)), "--diffusion-model", str(painter), "--llm", str(reader), "--vae", str(finisher), "-p", words, "--cfg-scale", "1.0", "--steps", str(PINNED["model"]["steps"]), "--sampling-method", "euler",
            "-W", str(wide), "-H", str(high), "--batch-count", str(many), "--seed", str(seed), "--offload-to-cpu", *(part for one in like for part in ("--ref-image", str(one))),
            "-o", str(Path(into) / "picture_%d.png"), "--output-begin-idx", str(first)]


def empty(file):
    """Whether hardly anything is on a picture: one color, or only noise that never became anything is a fault of the program and not a dark night"""
    with Image.open(file) as picture:
        return max(ImageStat.Stat(picture.convert("RGB").resize((64, 64))).stddev) < 3


def paint(words, into, many=3, like=(), shape="square", seed=None, patience=900, timeout=900, folder="program", side=0):
    """Paints the same words several times, each time another way. like: files of pictures that it goes by, up to 4, such as a thing of the game that shall look otherwise -> [files]. It waits for its turn
    in the line for the graphics card, and never paints beside a game"""
    if not (program(folder) and which()):
        raise NotThere(f"The painter isn't here yet. It would be {told(which() or advised() or 'small')}.")
    if why := in_the_way():
        raise Problem(why)
    into = Path(into)
    into.mkdir(parents=True, exist_ok=True)
    before = {*into.glob("picture_*.png")}
    first = 1 + max((int(file.stem.split("_")[1]) for file in before if file.stem.split("_")[1].isdigit()), default=-1)  # it would paint over those that are there
    seed = random.randrange(1 << 31) if seed is None else seed
    language_model_rests()
    try:
        done = turns.run(command(words, into, many, [*like][:4], shape, seed, folder, side, first), "a picture from words", timeout=timeout, folder=program(folder).parent, kind=turns.CARD, patience=patience)
    except subprocess.TimeoutExpired:
        raise Problem(f"After {timeout // 60} minutes no picture was there. The graphics card may be too busy or too small.") from None
    out = sorted({*into.glob("picture_*.png")} - before, key=lambda file: int(re.sub(r"\D", "", file.stem) or 0))
    if done.returncode or not out:
        last = [line for line in (done.stderr + "\n" + done.stdout).splitlines() if line.strip()][-3:]
        raise Problem(f"The painter stopped without a picture: {' | '.join(last)[:400]}")
    good = [file for file in out if not empty(file)]
    for file in out:
        if file not in good:
            file.unlink()
    return good


# ---- always up to date ----------------------------------------------------------------------------------------------------
def newest():
    """The newest release of the program that has a file for this system -> (version, site, name, bytes, checksum), or None. It asks GitHub, and tells it nothing"""
    here = PINNED["program"]["win32" if sys.platform == "win32" else "linux"]["file"]
    kind = re.compile(re.sub(r"[0-9a-f]{7}", "[0-9a-f]{7,}", re.escape(here)))  # the same name with the mark of another version in it
    asked = urllib.request.Request(f"https://api.github.com/repos/{PINNED['program']['repository']}/releases/latest", headers={"User-Agent": "aurora-toolset-mcp", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(asked, timeout=30) as answer:
        found = json.load(answer)
    for one in found.get("assets", ()):
        if kind.fullmatch(one["name"]) and str(one.get("digest", "")).startswith("sha256:"):
            site = f"https://github.com/{PINNED['program']['repository']}/releases/download/{found['tag_name']}/"
            return found["tag_name"], site, one["name"], one["size"], one["digest"].removeprefix("sha256:")
    return None


def is_due():
    """Whether it is time to look for a newer one: once a week"""
    return installed() and time.time() - notes().get("looked", 0) > WEEK


def renew(say=print, tells=None):
    """Looks for a newer program, tries it beside the old one, and changes over only if it paints as well and not much slower -> what became of it, in words. The old one stays until then, and the one
    that was no good isn't tried again"""
    if not installed():
        return "The painter isn't here yet."
    if why := in_the_way():
        return why
    now = notes()
    try:
        found = newest()
    except (urllib.error.URLError, OSError, ValueError, KeyError) as err:
        return f"Nobody could say whether there is a newer one ({getattr(err, 'reason', err)}). The one that is here goes on working."
    noted(looked=time.time())
    if not found or found[0] in (now.get("version", PINNED["program"]["version"]), *now.get("no good", ())):
        return f"{PINNED['program']['name']} is up to date: {now.get('version', PINNED['program']['version'])}."
    version, site, name, large, checksum = found
    say(f"There is a newer one: {version}, {large / 1e6:.0f} MB. It is tried first.")
    trial = HOME / "trial"
    try:
        unpacked(engine.download(name, large, checksum, site, HOME, tells), HOME / "next")
        seconds = {}
        for folder in ("program", "next"):
            began = time.monotonic()
            if not paint(TRIAL, trial / folder, many=1, seed=7, folder=folder, side=512):
                raise Problem("its picture was empty")
            seconds[folder] = time.monotonic() - began
        if seconds["next"] > 2 * seconds["program"] + 5:
            raise Problem(f"it took {seconds['next']:.0f} seconds for what takes {seconds['program']:.0f}")
        (HOME / "program").rename(HOME / "old")
        (HOME / "next").rename(HOME / "program")
        noted(version=version, before=now.get("version", PINNED["program"]["version"]))
        return f"{PINNED['program']['name']} is now {version}. It painted its trial picture in {seconds['next']:.0f} seconds."
    except (Problem, OSError, subprocess.SubprocessError) as err:
        noted(**{"no good": [*now.get("no good", ()), version][-20:]})
        return f"{version} was no good here: {err}. The old one stays, and that one isn't tried again."
    finally:
        if not program() and program("old"):  # it was cut off between the two: the old one goes back to its place
            (HOME / "old").rename(HOME / "program")
        for folder in ("old", "next", "trial", "download"):
            shutil.rmtree(HOME / folder, ignore_errors=True)


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--install", action="store_true")
    ask.add_argument("--yes", action="store_true")
    ask.add_argument("--size", choices=[*PINNED["model"]["sizes"]], default="")
    ask.add_argument("--newer", action="store_true")
    ask.add_argument("--remove", action="store_true")
    ask.add_argument("--try", dest="words", default="")
    given = ask.parse_args()
    try:
        if given.remove:
            if HOME.exists() and not given.yes and input(f"  Delete {HOME} with the painter and its model? (yes / no) ").strip().lower() not in ("y", "yes"):
                return 1
            print(f"  {remove():.1f} GB are free again.")
        elif given.newer:
            print(renew())
        elif given.words:
            print("\n".join(map(str, paint(given.words, HOME / "tried" / time.strftime("%Y%m%d-%H%M%S")))))
        elif given.install:
            size = given.size or which() or advised()
            if installed() and size == which():
                print("The painter is here already.")
                return 0
            if not size:
                install()
            print(f"  This downloads {told(size)}.")
            if not given.yes and input("  Shall it? (yes / no) ").strip().lower() not in ("y", "yes"):
                print("  Nothing was downloaded.")
                return 1
            install(size)
            print("  Ready. Say what something shall look like, and you see pictures of it before it is made.")
        else:
            ask.print_help()
    except (Problem, EOFError, KeyboardInterrupt) as err:
        print(f"\n  {err or 'Stopped.'}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
