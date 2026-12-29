#!/usr/bin/env python3
"""make_film.py -- the clip on the wiki's page of our toolset: somebody plays an area while their agent builds in it, stops, and goes on building.

    runtime\\python.exe docs\\make_film.py MODULE.mod AREA OUT.webp [PICTURES]

MODULE.mod: a module of your own, of which a copy is used. AREA: the file name of an area in it with some open floor and a fireplace, such as a tavern. PICTURES: a folder that keeps each single picture.
It needs the game, Node.js and a browser, and shows no window. The finished clip is in git, docs/film_playing.mjs says what happens in it.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aurora_mcp"))
import browser  # noqa: E402

RATE, WIDE, STAYS = 10, 900, 2500  # pictures in a second as in film_playing.mjs, dots across, and how long the last one stays, in ms


def filmed(module, area, into):
    """The window of our toolset with that module, and an agent beside it. Neither sees the folders of whoever makes the film"""
    with tempfile.TemporaryDirectory(prefix="film_") as made:
        folder = Path(made).resolve()
        home = folder / "home"
        for name in ("modules", "hak"):
            (home / name).mkdir(parents=True)
        shutil.copy(module, home / "modules" / "played.mod")
        env = os.environ | {"NWN_HOME": str(home), "NWN_USER_DIRECTORY": str(home), "TOOLSET_WINDOW": "address", "AURORA_PREVIEW": "address", "AURORA_EDITOR": "files", "AURORA_VOICE_INPUT": "later",
                            "AURORA_TRIAL": "", "STUCK_AFTER": "120", "AURORA_ONE_BROWSER": "1000"}
        node, quiet = shutil.which("node"), {"creationflags": 0x08000000} if os.name == "nt" else {}
        window = subprocess.Popen([node, str(ROOT / "toolset" / "main.mjs")], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, **quiet)
        try:
            address = json.loads(window.stdout.readline())["ready"]
            agent = json.dumps([sys.executable, "-X", "utf8", str(ROOT / "aurora_mcp" / "aurora_mcp.py")])
            subprocess.run([node, str(ROOT / "docs" / "film_playing.mjs"), browser.on_windows(), str(folder), str(into), address, agent, str(into), str(home / "modules" / "played.mod"), area],
                           env=env, check=True, stdout=sys.stdout, stderr=sys.stderr, **quiet)
        finally:
            window.terminate()
            window.wait()


def bound(pictures, out, wide=WIDE, rate=RATE, stays=STAYS, quality=55):
    """One moving picture of them"""
    all_of_them = [Image.open(one).convert("RGB") for one in pictures]
    small = [one.resize((wide, round(one.height * wide / one.width)), Image.LANCZOS) for one in all_of_them]
    small[0].save(out, save_all=True, append_images=small[1:], duration=[1000 // rate] * (len(small) - 1) + [stays], loop=0, quality=quality, method=6)
    return out.stat().st_size


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory(prefix="film_") as spare:
        kept = Path(sys.argv[4] if len(sys.argv) > 4 else spare).resolve()
        filmed(Path(sys.argv[1]), sys.argv[2], kept)
        print(f"{sys.argv[3]}: {bound(sorted(kept.glob('[0-9]*.jpg')), Path(sys.argv[3])) / 1e6:.1f} MB")
