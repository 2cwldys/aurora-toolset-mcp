"""Takes the pictures of our own toolset in the wiki anew, after its window has changed. It needs the installed game, Node.js and a browser. No window opens, the game is never started, and no module of yours is
read: the game is given a user folder of its own, in the temporary folder, and a small harbor with a tavern is built into it (docs/shots.mjs).

    runtime/python.exe -X utf8 docs/make_shots.py                          all of them, into docs/images
    runtime/python.exe -X utf8 docs/make_shots.py --only menus,talk        only these
    runtime/python.exe -X utf8 docs/make_shots.py --module FILE.mod        on a copy of this module, which has to hold what docs/shots.mjs builds
    runtime/python.exe -X utf8 docs/make_shots.py --out FOLDER             somewhere else, to look first

Look at every picture before you keep it: a face should be seen, it should be bright enough, and it has to show what the page says."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aurora_mcp"))
import find_game  # noqa: E402  must come before nwn.environ is used
import browser  # noqa: E402
import shelf  # noqa: E402

WHOLE, MIDDLE, RIGHT, WIDE = (0, 0, 1280, 800), (296, 104, 932, 800), (296, 104, 1280, 800), (0, 0, 1600, 900)
EDGE = 24  # so much of what is around a box is seen, too
# picture of the wiki -> (the screen that docs/shots.mjs saved, which part of it. None: the box that was open)
CROPS = {"guard": ("bar", WIDE), "kit": ("bar", (0, 0, 1600, 560)), "menus": ("menus", WIDE), "scripts": ("scripts", None), "everything": ("everything", None), "cut": ("tavern", MIDDLE), "show": ("show", RIGHT), "walk": ("walk", MIDDLE), "ruler": ("ruler", WHOLE),
         "cast": ("cast", (296, 104, 1280, 726)), "many": ("many", WHOLE), "shared": ("shared", (0, 104, 1280, 800)), "rows": ("rows", (296, 164, 1280, 620)), "sets": ("sets", WHOLE),
         "own": ("own", WHOLE), "encounter": ("encounter", WHOLE), "check_search": ("check_search", MIDDLE), "list": ("list", WIDE), "search": ("search", (0, 104, 1280, 640)),
         "marks": ("marks", (296, 104, 932, 500)), "try": ("try", MIDDLE), "talk_played": ("talk_played", (296, 104, 932, 730)),
         "writ_paper": ("writ_paper", MIDDLE), "writ_book": ("writ_book", MIDDLE)}
TURNED = (400, 250, 910, 660)  # the whole tavern before and after it is turned, side by side


def keep(picture, path):
    """As webp under 250 KB"""
    for quality in range(82, 20, -6):
        picture.save(path, "WEBP", quality=quality, method=6)
        if path.stat().st_size < 250_000:
            return


def cut_out(screens, out, asks):
    """The pictures of the wiki out of the saved screens -> names that were written. asks: {screen: where the box stood in it}"""
    shelf.load()
    from PIL import Image

    def part(screen, box):
        return Image.open(screens / f"{screen}.png").convert("RGB").crop(box)

    made = []
    for name, (screen, box) in CROPS.items():
        if (screens / f"{screen}.png").is_file():
            left, top, right, bottom = box or asks[screen]
            keep(part(screen, box or (left - EDGE, top - EDGE, right + EDGE, bottom + EDGE)), out / f"toolset_{name}.webp")
            made.append(name)
    if (screens / "cut_all.png").is_file() and (screens / "turned.png").is_file():
        both = Image.new("RGB", (1032, 410), (15, 17, 22))
        both.paste(part("cut_all", TURNED), (0, 0))
        both.paste(part("turned", TURNED), (522, 0))
        keep(both, out / "toolset_turned.webp")
        made.append("turned")
    return made


def main(argv=None):
    ask = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ask.add_argument("--module", type=Path)
    ask.add_argument("--only", default="")
    ask.add_argument("--out", type=Path, default=ROOT / "docs" / "images")
    given = ask.parse_args(argv)
    node, chrome = shutil.which("node"), browser.on_windows()
    if not (find_game.game() and node and chrome):
        print("  This needs the installed game, Node.js and a browser.")
        return 1
    given.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="shots_", ignore_cleanup_errors=True) as temporary:
        folder = Path(temporary).resolve()
        (folder / "home" / "modules").mkdir(parents=True)
        (folder / "screens").mkdir()
        if given.module:
            shutil.copyfile(given.module, folder / "home" / "modules" / "the_drowned_bell.mod")
        env = os.environ | {"TOOLSET_WINDOW": "address", "NWN_HOME": str(folder / "home"), "AURORA_ONE_BROWSER": "600", "AURORA_TRIAL": "", "AURORA_MOONGLOW_HOME": str(folder / "none")}
        env.pop("TOOLSET_DATA", None)  # the window has to look where the engine draws
        env.pop("TOOLSET_ENGINE", None)
        window = subprocess.Popen([node, str(ROOT / "toolset" / "main.mjs")], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, creationflags=browser.NO_WINDOW, env=env)
        try:
            url = json.loads(window.stdout.readline())["ready"]
            got = subprocess.run([node, str(ROOT / "docs" / "shots.mjs"), chrome, str(folder), str(folder / "screens"), url, "open" if given.module else "build", given.only],
                                 capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW, env=env, timeout=700)
        finally:
            window.terminate()
            window.wait(60)
        if got.returncode:
            print(got.stderr[-2000:])
            return 1
        said = json.loads(got.stdout)
        failed, made = said["failed"], cut_out(folder / "screens", given.out, said["asks"])
    print(f"  {len(made)} pictures in {given.out}: {', '.join(made)}")
    for name, why in failed.items():
        print(f"  FAILED {name}: {why}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
