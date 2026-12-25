"""Finds the game's folder and the user's Neverwinter Nights folder: from Steam, GOG or Beamdog, on any drive, and with Documents in OneDrive.

Import this before anything that uses nwn.environ. What the user says comes first (NWN_ROOT and NWN_HOME, or "game folder" and "user folder" in settings.txt), then what the installers
told Windows, whose registry is only read, then the usual places. It never searches through a disk. If nothing helps, setup.cmd asks: python find_game.py --ask

On Linux the toolset runs through Wine. Steam, Heroic, Lutris and Bottles keep their games in their own places, which Wine's registry doesn't know: on_linux() reads the launchers' lists.
There python3 find_game.py --linux, or linux/aurora.sh find, says what is there and which Wine prefix belongs to it."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
SETTINGS = HOME / "settings.txt"
UNINSTALL, GOG = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", r"SOFTWARE\GOG.com\Games"


def documents():
    """The Documents folder Windows really uses."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
        return Path(os.path.expandvars(winreg.QueryValueEx(key, "Personal")[0]))


def is_game(folder):
    """Is this the Enhanced Edition? The old game and Neverwinter Nights 2 look different"""
    return (Path(folder) / "data" / "nwn_base.key").is_file()


def told(name):
    """A folder the user wrote into settings.txt, such as "game folder: D:\\Games\\Neverwinter Nights" """
    try:
        found = re.search(rf"(?mi)^[ \t]*{name}[ \t]*[:=][ \t]*[\"']?([^\r\n\"']+?)[\"']?(?:[ \t]+#.*)?[ \t]*$", SETTINGS.read_text("utf-8-sig"))
    except (OSError, UnicodeDecodeError):
        return []
    return [Path(found[1])] if found else []


def installed():
    """The folders that Steam, GOG and other installers told Windows for this game"""
    import winreg
    for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            for place, title, folder in ((UNINSTALL, "DisplayName", "InstallLocation"), (GOG, "gameName", "path")):
                try:
                    every = winreg.OpenKey(root, place, 0, winreg.KEY_READ | view)
                except OSError:
                    continue
                with every:
                    for number in range(winreg.QueryInfoKey(every)[0]):
                        try:
                            with winreg.OpenKey(every, winreg.EnumKey(every, number)) as one:
                                if "neverwinter nights" in str(winreg.QueryValueEx(one, title)[0]).lower():
                                    yield Path(str(winreg.QueryValueEx(one, folder)[0]).strip('"'))
                        except OSError:
                            continue


def usual():
    """Where Steam and Beamdog put it if nobody chose another place"""
    programs = Path(os.environ.get("ProgramFiles(x86)") or r"C:\Program Files (x86)")
    yield programs / "Steam" / "steamapps" / "common" / "Neverwinter Nights"
    for library in (Path.home() / "Beamdog Library", programs / "Beamdog"):
        yield from sorted(library.glob("[0-9]*"))


APP = "704450"  # the game's number at Steam


def there(path):
    """A path of Linux, as this Python opens it: through Wine all of Linux is drive Z:"""
    return Path(f"Z:{path}" if sys.platform == "win32" and str(path).startswith("/") else path)


def linux_name(path):
    """As the programs of Linux call it"""
    return str(path).replace("\\", "/").removeprefix("Z:")


def listed(path, pattern=None):
    """What a launcher wrote down: its JSON, or all that a pattern finds in the text. Nothing if it isn't there or looks different than expected"""
    try:
        text = path.read_text("utf-8", "replace")
        return re.findall(pattern, text) if pattern else json.loads(text)
    except (OSError, ValueError):
        return [] if pattern else {}


def steam(home):
    """-> (game, Wine prefix or None, Wine or None, whose)"""
    roots = [home / place for place in (".steam/steam", ".steam/root", ".local/share/Steam", ".var/app/com.valvesoftware.Steam/.local/share/Steam", ".var/app/com.valvesoftware.Steam/data/Steam",
                                        "snap/steam/common/.local/share/Steam")]
    libraries = [there(found.replace("\\\\", "\\")) for root in roots for found in listed(root / "steamapps" / "libraryfolders.vdf", r'"path"\s+"([^"]+)"')]
    for library in dict.fromkeys((*roots, *libraries)):
        apps = library / "steamapps"
        prefix = apps / "compatdata" / APP / "pfx"
        wine = next((there(f"{proton}/{part}/bin/wine") for proton, part in listed(prefix.parent / "config_info", r"(?m)^(.+?)/(files|dist)/")), None)  # which Proton made it
        yield apps / "common" / "Neverwinter Nights", prefix, wine, "Steam"


def heroic(home):
    """GOG through Heroic"""
    for config in (home / ".config" / "heroic", home / ".var/app/com.heroicgameslauncher.hgl/config/heroic"):
        games = listed(config / "gog_store" / "installed.json")
        for one in games.get("installed", []) if isinstance(games, dict) else []:
            if not isinstance(one, dict) or not one.get("install_path"):
                continue
            own = listed(config / "GamesConfig" / f"{one.get('appName')}.json")
            own = own.get(str(one.get("appName")), {}) if isinstance(own, dict) else {}
            wine = (own.get("wineVersion") or {}) if isinstance(own, dict) else {}
            program = str(wine.get("bin") or "")
            if wine.get("type") == "proton" and program:  # its start script; the Wine itself lies beside it
                program = str(Path(program).parent / "files" / "bin" / "wine")
            yield there(one["install_path"]), there(own["winePrefix"]) if own.get("winePrefix") else None, there(linux_name(program)) if program else None, "Heroic"


def in_prefix(prefix):
    """The game inside of a Wine prefix, where the installers of GOG and Beamdog put it"""
    disk = prefix / "drive_c"
    for place in ("GOG Games", "Program Files (x86)/GOG Galaxy/Games", "Program Files/GOG Galaxy/Games", "Games", "Program Files (x86)/Steam/steamapps/common", "Program Files (x86)", "Program Files"):
        yield from sorted((disk / place).glob("Neverwinter Nights*"))
    yield from sorted(disk.glob("users/*/Beamdog Library/[0-9]*"))
    yield from sorted((disk / "Program Files (x86)" / "Beamdog").glob("[0-9]*"))


def prefixes(home):
    """Lutris, Bottles and plain Wine"""
    for base in (home / ".local/share/lutris", home / ".config/lutris", home / ".var/app/net.lutris.Lutris/data/lutris", home / ".var/app/net.lutris.Lutris/config/lutris"):
        for file in sorted((base / "games").glob("*.yml")):
            for found in listed(file, r"(?m)^\s+prefix:\s*['\"]?([^'\"\r\n]+?)['\"]?\s*$"):
                yield there(found), "Lutris"
    for base in (home / ".local/share/bottles/bottles", home / ".var/app/com.usebottles.bottles/data/bottles/bottles"):
        for bottle in sorted(base.glob("*")):
            yield bottle, "Bottles"
    yield there(os.environ.get("WINEPREFIX") or home / ".wine"), "Wine"


def on_linux(home):
    """All that the launchers of a Linux user know -> [(game, Wine prefix or None, Wine or None, whose)]. One with the toolset comes first"""
    found = {}
    for one in (*steam(home), *heroic(home), *((game, prefix, None, whose) for prefix, whose in prefixes(home) for game in in_prefix(prefix))):
        try:
            if is_game(one[0]):
                found.setdefault(one[0].resolve(), (one[0], *(part if part and part.exists() else None for part in one[1:3]), one[3]))
        except OSError:
            continue
    return sorted(found.values(), key=lambda one: not (one[0] / "bin" / "win32" / "nwtoolset.exe").is_file())


def linux_home():
    """The home folder of the Linux user, or None on Windows. linux/aurora.sh tells it, because Wine has its own"""
    told = os.environ.get("AURORA_HOME") or ("" if sys.platform == "win32" else str(Path.home()))
    return there(told) if told else None


def say_linux(home):
    """For linux/aurora.sh find -> the exit code"""
    found = on_linux(home)
    if not found:
        print("  Steam, Heroic, Lutris, Bottles and ~/.wine don't have Neverwinter Nights: Enhanced Edition. If you have it elsewhere, write its folder into settings.txt: game folder: Z:\\path\\to\\the game")
        return 1
    quoted = lambda text: "'" + text.replace("'", "'\\''") + "'"
    for game, prefix, wine, whose in found:
        print(f"  {whose}: {linux_name(game)}")
        if not (game / "bin" / "win32" / "nwtoolset.exe").is_file():
            print("    This is the version for Linux, which has no toolset. " + ("In Steam: Properties > Compatibility, choose a Proton version, then let it download." if whose == "Steam" else "Install the one for Windows."))
            continue
        print(f"    export NWN_ROOT={quoted('Z:' + linux_name(game).replace('/', chr(92)))}")
        if prefix:
            print(f"    export WINEPREFIX={quoted(linux_name(prefix))}")
        else:
            print("    It has no Wine prefix yet: start the game once, or keep the usual one, ~/.wine")
        if wine:
            print(f"    export WINE={quoted(linux_name(wine))}     # the Wine that made this prefix: another one would change it")
    print("  Copy the lines of the one you want into the terminal, then: linux/aurora.sh setup")
    return 0


def usual_on_linux():
    home = linux_home()
    return [game for game, *_ in on_linux(home) if (game / "bin" / "win32" / "nwtoolset.exe").is_file()] if home else []


def game():
    """The game's folder, or None"""
    for find in (lambda: told("game folder"), installed, usual, usual_on_linux):
        try:
            for folder in find():
                if folder.is_absolute() and is_game(folder):
                    return folder
        except (ImportError, OSError):  # Linux has no registry
            continue
    return None


def user_folder():
    """The folder with modules, hak and so on, or None: nwn.environ looks in the usual places itself"""
    for find in (lambda: told("user folder"), lambda: [documents() / "Neverwinter Nights"]):
        try:
            for folder in find():
                if folder.is_dir():
                    return folder
        except OSError:
            continue
    return None


def remember(folder, name="game folder"):
    """Writes it into settings.txt, where the user can change it"""
    try:
        text = SETTINGS.read_text("utf-8-sig")
    except OSError:
        text = "# What you like. Change it here, or tell the agent.\n"
    line = f"{name}: {folder}"
    text, there = re.subn(rf"(?mi)^[ \t]*{name}[ \t]*[:=].*$", lambda _: line, text)
    SETTINGS.write_text(text if there else f"{text.rstrip()}\n\n# Where the game is, because it wasn't found by itself\n{line}\n", "utf-8")


def by_everything(program):
    """Asks Everything, which knows all file names of the computer, for the toolset only"""
    out = subprocess.run([program, "-n", "50", "nwtoolset.exe"], capture_output=True, text=True, errors="replace", timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    folders = {Path(line.strip()).parents[2] for line in out.splitlines() if line.strip().lower().endswith("\\bin\\win32\\nwtoolset.exe")}
    return sorted(folder for folder in folders if is_game(folder))


def ask(say=input):
    """For setup.cmd, with the user in front of it -> the exit code"""
    if os.environ.get("NWN_ROOT") or game():
        return 0
    print("  Your game isn't where Steam, GOG or Beamdog usually put it.")
    program = shutil.which("es") or next((str(p) for p in (HOME / "submodules" / "ES").rglob("es.exe")), None)
    found = []
    if program and say("  May I ask the program Everything where nwtoolset.exe is? It asks for nothing else. (y/n) ").strip().lower().startswith("y"):
        try:
            found = by_everything(program)
        except (OSError, subprocess.SubprocessError):
            pass
        print(f"  Found: {found[0]}" if found else "  Everything didn't find it, or it isn't running.")
    if not found:
        folder = say("  Its folder, the one that holds bin and data (or only Enter): ").strip().strip('"')
        if not folder:
            return 1
        if not is_game(folder):
            print(f"  That isn't it: there is no data\\nwn_base.key in {folder}")
            return 1
        found = [Path(folder)]
    remember(found[0])
    print("  Remembered in settings.txt.")
    return 0


if __name__ == "__main__":
    if "--linux" in sys.argv:
        sys.exit(say_linux(linux_home() or Path.home()))
    sys.exit(ask() if "--ask" in sys.argv else 0 if game() else 1)

if sys.platform == "win32":
    for variable, find_it in (("NWN_HOME", user_folder), ("NWN_ROOT", game)):
        if not os.environ.get(variable) and (place := find_it()):
            os.environ[variable] = str(place)
