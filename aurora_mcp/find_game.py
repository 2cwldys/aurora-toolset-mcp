"""Finds the game's user folder even when Windows keeps Documents somewhere else, such as OneDrive.

Import this before anything that uses nwn.environ.
"""
import os
import sys
from pathlib import Path


def documents():
    """The Documents folder Windows really uses."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
        return Path(os.path.expandvars(winreg.QueryValueEx(key, "Personal")[0]))


if sys.platform == "win32" and not os.environ.get("NWN_HOME"):
    try:
        home = documents() / "Neverwinter Nights"
        if home.is_dir():
            os.environ["NWN_HOME"] = str(home)
    except OSError:
        pass  # nwn.environ looks in the usual places itself
