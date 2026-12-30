"""The game, for tests: it takes the same words as nwmain, plays the module that they name in our own world without a window, and writes what the script au_tour finds into the same file as the game would.

    AURORA_GAME = ["python", "tools/pretend_game.py", "nwscript.nss of a made-up game or -", "how it behaves"]   and then what aurora_mcp/realgame.py adds: +TestNewModule NAME -userdirectory FOLDER
How it behaves: "well", "nobody" (nobody ever comes into the module), "breaks" (it ends after the second row), "stands" (after the third row nothing happens any more)"""
import contextlib
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "aurora_mcp"
sys.path[:0] = [str(HERE), str(HERE / "libraries" / "gamescripts")]
import find_game  # noqa: E402, F401  before nwn
import modfile  # noqa: E402
import playthrough  # noqa: E402
import terrain  # noqa: E402
from module_check import load_gff  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

TABLE = "au_tour"


def played(files, source):
    """Everything that happens from the moment in which the player comes in -> the rows of the table"""
    def find(name):
        with contextlib.suppress(ValueError, KeyError):
            return files.get(name) or (source if name == "nwscript.nss" and source else terrain.found_file(name)[0])

    if source:  # a made-up game has numbers of its own for the functions
        for name in [name for name in files if name.endswith(".nss")]:
            files[f"{name[:-4]}.ncs"] = Compiler(find, debug_info=False).compile(name)[0]
    root = load_gff(files["module.ifo"])[0]
    game = playthrough.Game(files, find)
    game.do(["begins", str(root["Mod_Entry_Area"]).lower(), *(float(root.get(f"Mod_Entry_{axis}", 0)) for axis in "XYZ"), 0.0])
    for _ in range(40):
        game.do(["waits", 60])
        if (base := game.world.__dict__.get("bases", {}).get(("campaign", TABLE))) and base[0].execute("select 1 from seen where what = 'over'").fetchone():
            break
    return base[0].execute("select * from seen order by id").fetchall()


def module_of(path):
    with path.open("rb") as file:
        return dict(modfile.read(file).files)


def main(given):
    source, how, start, name, _, home = given
    assert start == "+TestNewModule", start
    home = Path(home)
    assert (home / "settings.tml").is_file() and (home / "localvault").is_dir(), "the folder isn't ready"
    rows = played(module_of(home / "modules" / f"{name}.mod"), Path(source).read_bytes() if source != "-" else None)
    if how == "nobody":
        time.sleep(60)
    with contextlib.closing(sqlite3.connect(home / "database" / f"{TABLE}.sqlite3", isolation_level=None)) as base:
        base.execute("create table seen (id integer primary key, stop integer, what text, area text, x real, y real, z real, there integer, name text, away real, doing integer, talks integer, hour integer, words text)")
        for n, row in enumerate(rows, 1):
            base.execute(f"insert into seen values ({', '.join('?' * len(row))})", row)
            time.sleep(0.05)
            if how == "breaks" and n == 2:
                return
            if how == "stands" and n == 3:
                time.sleep(60)
        time.sleep(60)  # the game stays open until somebody closes it


if __name__ == "__main__":
    main(sys.argv[1:])
