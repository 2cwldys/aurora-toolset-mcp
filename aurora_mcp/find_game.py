"""Finds the game's folder and the user's Neverwinter Nights folder: from Steam, GOG or Beamdog, on any drive, and with Documents in OneDrive.

Import this before anything that uses nwn.environ. What the user says comes first (NWN_ROOT and NWN_HOME, or "game folder" and "user folder" in settings.txt), then what the installers
told Windows, whose registry is only read, then the usual places. It never searches through a disk. If nothing helps, setup.cmd asks: python find_game.py --ask"""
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


def game():
    """The game's folder, or None"""
    for find in (lambda: told("game folder"), installed, usual):
        try:
            for folder in find():
                if folder.is_absolute() and is_game(folder):
                    return folder
        except OSError:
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
    sys.exit(ask() if "--ask" in sys.argv else 0 if game() else 1)

if sys.platform == "win32":
    for variable, find_it in (("NWN_HOME", user_folder), ("NWN_ROOT", game)):
        if not os.environ.get(variable) and (place := find_it()):
            os.environ[variable] = str(place)
