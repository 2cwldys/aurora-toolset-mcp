"""Pictures from words, so that everybody sees how something shall look before it is modeled: our own copy of stable-diffusion.cpp, the program that paints, and of a picture model (extras.py fetches both).

It runs without a window, only while it paints, and talks to nobody: words and pictures stay on this computer. The graphics card holds one model at a time. Before it paints, the model of the local agent
leaves the card, and that comes back by itself with its next question. While a game runs it paints nothing."""
import contextlib
import json
import random
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import extras  # first: it knows where the others lie
import engine
import graphics
import turns
from extras import NotThere, Piece, Problem
from PIL import Image, ImageStat

SIDE = 1024  # of a square picture. The sides of others are changed so that they have about as many points
MEASURED = 5  # so many of the last measurements of a kind count: the largest of them
SLOWER = 1.6  # times as long as alone: then the two were in each other's way
TRIAL = "a wooden barrel with iron bands, plain light gray background"


def card():
    """(name, GB) of the graphics card that paints, or None"""
    return next(iter(engine.cards()), None)


def models_there():
    """The models of the local agent that are loaded -> [(name, GB that they have of the graphics card)]"""
    with contextlib.suppress(OSError, ValueError, KeyError):
        if host := engine.address():
            with urllib.request.urlopen(f"{host}/api/ps", timeout=5) as answer:
                return [(one["name"], one.get("size_vram", 0) / 2**30) for one in json.load(answer)["models"]]
    return []


def on_the_card(extra, name, does, kind, who, work, patience=600):
    """Does one work of this extra on the graphics card, in its turn -> what work() gives: a finished program with its returncode. The local model stays if both have room, else it leaves first and comes back with
    its next question. kind: what needs about the same memory and time, such as "1024 x 1024, 3": both were measured the last times, and the first time nobody knows it, so then it has the card for itself.
    If it fails or crawls beside the model, that was too little room after all: it is done once more without it, and remembered. who: how it is called in the line"""
    with turns.turn(turns.CARD, who, patience=patience):
        known, there, before = extra.notes(), models_there(), graphics.memory()
        needs, took = (max(known.get(what, {}).get(kind, ()), default=0) for what in ("needs", "took"))
        if there and needs and took and graphics.room_for(needs, known.get("crowded", 0)):
            with graphics.at_work(name, does, beside=True):
                began, done, fault = time.monotonic(), None, None
                try:
                    done = work()
                except subprocess.TimeoutExpired as err:
                    fault = err
            crawls = time.monotonic() - began > SLOWER * took
            if fault or done.returncode or crawls:
                extra.noted(crowded=max(known.get("crowded", 0), round(before[1] - before[0] - needs, 2)))
            if not (fault or done.returncode):
                return done
            there = models_there()
        left = language_model_rests() if there else []
        alone = not there or bool(left) and graphics.became_free(sum(size for one, size in there if one in left), before)
        with graphics.at_work(name, does) as on:
            began = time.monotonic()
            done = work()
        if alone and on.peak and not done.returncode and not models_there():  # one that came in the middle of it would count as well
            known = extra.notes()
            extra.noted(**{what: known.get(what, {}) | {kind: [*known.get(what, {}).get(kind, ()), one][-MEASURED:]} for what, one in (("needs", on.peak), ("took", round(time.monotonic() - began, 1)))})
        return done


def language_model_rests():
    """The model of the local agent leaves the graphics card, once it has answered what it is just asked. It comes back with the next question -> the names of those that left"""
    left = []
    with contextlib.suppress(OSError, ValueError, KeyError):
        if host := engine.address():
            for name, _ in models_there():
                asked = urllib.request.Request(f"{host}/api/generate", json.dumps({"model": name, "keep_alive": 0}).encode(), {"Content-Type": "application/json"})
                urllib.request.urlopen(asked, timeout=120).close()
                left.append(name)
    return left


def sides(shape):
    """"wide", "tall" or anything else for a square -> (width, height), about as many points for each"""
    return {"wide": (1216, 832), "tall": (832, 1216)}.get(shape, (SIDE, SIDE))


def empty(file):
    """Whether hardly anything is on a picture: one color, or only noise that never became anything is a fault of the program and not a dark night"""
    with Image.open(file) as picture:
        return max(ImageStat.Stat(picture.convert("RGB").resize((64, 64))).stddev) < 3


class Painter(extras.Extra):
    name, title, about = "pictures", "The painter", "Image help: pictures from your words, before something is modeled. You take the one you like"

    # ---- what is needed ----
    def advised(self, memory=None):
        """Which size of the model suits the graphics card: "large", "small", or "" if it is too small for either"""
        memory = (card() or ("", 0))[1] if memory is None else memory
        return next((name for name, one in self.pinned["sizes"].items() if memory >= one["from GB"] - 0.5), "")

    def model(self, size):
        """What the program needs besides itself -> {what it is for: Piece}"""
        out = {}
        for part, one in {"painter": self.pinned["sizes"][size], "reader": self.pinned["reader"], "finisher": self.pinned["finisher"]}.items():
            owner, name, revision, *folders, file = one["file"].split("/")
            out[part] = Piece("/".join(("https://huggingface.co", owner, name, "resolve", revision, *folders, "")), file, one["size"], one["checksum"], "models")
        return out

    def pieces(self, size=""):
        one = self.pinned["program"]["win32" if sys.platform == "win32" else "linux"]
        site = f"https://github.com/{self.pinned['repository']}/releases/download/{self.pinned['version']}/"
        return [Piece(site, one["file"], one["size"], one["checksum"], "program"), *self.model(size or self.chosen() or "small").values()]

    def program(self, folder="program"):
        """The file that is run, or None"""
        return next(iter(sorted((self.home / folder).rglob("sd-cli.exe" if sys.platform == "win32" else "sd-cli"))), None)

    def which(self):
        """The size of the model that is here whole, or \"\""""
        return next((size for size in self.pinned["sizes"] if all(map(self.there, self.model(size).values()))), "")

    def chosen(self):
        return self.which() or self.advised()

    def installed(self):
        return bool(self.program() and self.which())

    def unfit(self):
        return "" if self.chosen() else "This needs a graphics card with at least 4 GB of memory of its own. Without one a single picture takes many minutes."

    def suits(self):
        return f". It suits your {one[0]} with {one[1]:.0f} GB" if (one := card()) else ""

    def busy(self):
        return f"{game} is running, and a picture needs the whole graphics card. Try again when it is closed." if (game := turns.game()) else ""

    # ---- painting ----
    def command(self, words, into, many, like, shape, seed, folder="program", side=0, first=0, repeats=False):
        (wide, high), model = (side, side) if side else sides(shape), {part: str(self.home / one.into / one.name) for part, one in self.model(self.which()).items()}
        return [str(self.program(folder)), "--diffusion-model", model["painter"], "--llm", model["reader"], "--vae", model["finisher"], "-p", words, "--cfg-scale", "1.0", "--steps", str(self.pinned["steps"]),
                "--sampling-method", "euler", "-W", str(wide), "-H", str(high), "--batch-count", str(many), "--seed", str(seed), "--offload-to-cpu", *(part for one in like for part in ("--ref-image", str(one))),
                "-o", str(Path(into) / "picture_%d.png"), "--output-begin-idx", str(first), *(["--circular"] if repeats else [])]

    def paint(self, words, into, many=3, like=(), shape="square", seed=None, patience=900, timeout=900, folder="program", side=0, repeats=False):
        """Paints the same words several times, each time another way. like: files of pictures that it goes by, up to 4, such as a thing of the game that shall look otherwise;
        repeats: it goes on beside itself, as a floor has to -> [files]. It waits for its
        turn in the line for the graphics card, and never paints beside a game"""
        if not (self.program(folder) and self.which()):
            raise NotThere(f"The painter isn't here yet. It would be {self.told()}.")
        if why := self.busy():
            raise Problem(why)
        into = Path(into).resolve()  # the program runs in a folder of its own, and a short path would count from there
        into.mkdir(parents=True, exist_ok=True)
        before = {*into.glob("picture_*.png")}
        first = 1 + max((int(file.stem.split("_")[1]) for file in before if file.stem.split("_")[1].isdigit()), default=-1)  # it would paint over those that are there
        seed = random.randrange(1 << 31) if seed is None else seed
        (wide, high), like = (side, side) if side else sides(shape), [*like][:4]
        kind = f"{self.which()}, {max(wide, high)} x {min(wide, high)}{f' after {len(like)}' if like else ''}, {many}"
        try:
            done = on_the_card(self, self.title, f"Paints {'a picture' if many == 1 else f'{many} pictures'}: {words}", kind, "a picture from words", lambda: self.started(
                self.command(words, into, many, like, shape, seed, folder, side, first, repeats), "a picture from words", timeout=timeout, folder=self.program(folder).parent, kind=turns.CARD, patience=patience), patience)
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

    def works(self, folder):
        began = time.monotonic()
        if not self.paint(TRIAL, self.home / "trial" / folder, many=1, seed=7, folder=folder, side=512):
            raise Problem("its picture was empty")
        return time.monotonic() - began

    def newest(self):
        return extras.newest_release(self.pinned["repository"], self.pinned["program"]["win32" if sys.platform == "win32" else "linux"]["newer"])

    def used(self, words):
        return "\n".join(map(str, self.paint(words, self.home / "tried" / time.strftime("%Y%m%d-%H%M%S"))))


here = Painter()
