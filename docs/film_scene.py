#!/usr/bin/env python3
"""film_scene.py -- a clip of what the preview page shows for some calls, such as people who move, for a page of the wiki.

    runtime\\python.exe docs\\film_scene.py OUT.webp SECONDS "CALL" ["CALL" ...] [--module MODULE.mod] [--title WORDS] [--size 960x540] [--eye "LEFT UP NEAR"] [--at "X Y Z"] [--rate 15] [--quality 60] [--pictures FOLDER]

CALL: as a kept result has it, make_movement(what="hammers; sweeps"), or the name of a file with one in each line. Nothing is made: the calls are only shown, on a copy of the module on paper, and the last scene is filmed, or the last with these words in its title. SECONDS: as long as the
clip is. If its movements take 1.5 and 2 seconds, 6 is a good length, for then it goes on without a jump. eye: how far the view is turned to the left and up, in degrees, and how near it is: 1 is as the page
shows it. at: what is in the middle, in meters as in the area. It needs the game, Node.js and a browser, and shows no window.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aurora_mcp"))
import browser  # noqa: E402
import kept  # noqa: E402
import make_film  # noqa: E402
import paper  # noqa: E402


def filmed(calls, module, title, more, into):
    """The pictures of the last scene with these words in its title that the calls show"""
    with paper.opened(module=module, looks_first=True) as made, tempfile.TemporaryDirectory(prefix="film_") as folder:
        import aurora_mcp
        for call in calls:
            tool, given = kept.meant(call)
            print(" ".join(" ".join(map(str, made.call(tool, **given))).split())[:600])
        scene = next(one["id"] for one in reversed(made.on_page()) if title.lower() in one["title"].lower())
        aurora_mcp.page.start()
        aurora_mcp.page.tell(show=scene)
        subprocess.run([make_film.shutil.which("node"), str(ROOT / "docs" / "film_scene.mjs"), browser.on_windows(), folder, "", aurora_mcp.page.url, scene, str(into), *map(str, more)],
                       check=True, stdout=sys.stdout, stderr=sys.stderr, creationflags=browser.NO_WINDOW)


if __name__ == "__main__":
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name, more in (("out", {}), ("seconds", {"type": float}), ("calls", {"nargs": "+"}), ("--module", {"type": Path}), ("--title", {"default": ""}), ("--size", {"default": "960x540"}), ("--eye", {"default": "0 0 1"}), ("--at", {"default": ""}), ("--rate", {"type": int, "default": 15}),
                       ("--quality", {"type": int, "default": 60}), ("--pictures", {})):
        asked.add_argument(name, **more)
    said = asked.parse_args()
    calls = [line for one in said.calls for line in (Path(one).read_text("utf-8").splitlines() if one.endswith(".txt") else [one]) if line.strip()]
    with tempfile.TemporaryDirectory(prefix="film_") as spare:
        pictures = Path(said.pictures or spare).resolve()
        filmed(calls, said.module, said.title, [said.rate, said.seconds, *said.size.split("x"), *said.eye.split(), *said.at.split()], pictures)
        size = make_film.bound(sorted(pictures.glob("[0-9]*.jpg")), Path(said.out), int(said.size.split("x")[0]), said.rate, 1000 // said.rate, said.quality)
        print(f"{said.out}: {size / 1e6:.1f} MB")
