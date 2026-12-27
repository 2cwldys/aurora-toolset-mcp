"""Programs of Linux for this server, which runs through Wine there: Node.js, Blender, a browser, ffmpeg and the upscaler with the graphics card work better, or only, as programs of Linux.

A program of Linux gives nothing back to one of Windows: no exit code, no output. So linux/outside.sh starts it, and both talk through files in a folder of their own."""
import contextlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import allowed

HOME = Path(__file__).resolve().parent.parent
SCRIPT = HOME / "linux" / "outside.sh"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PLACES = ("/usr/local/bin", "/usr/bin", "/bin", "/snap/bin", "/var/lib/flatpak/exports/bin")
BROWSERS = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "microsoft-edge", "microsoft-edge-stable", "brave-browser")


def here():
    """Is this Linux? Through Wine Python says Windows"""
    if sys.platform != "win32":
        return sys.platform == "linux"
    import ctypes
    return hasattr(ctypes.windll.ntdll, "wine_get_version") and Path("Z:/bin/bash").exists()


def name_of(path):
    """The name of a file for the programs of Linux: Wine's drive Z: is all of Linux, the others are links in its prefix"""
    text = str(path) if str(path).startswith("/") else str(Path(path).resolve())
    if sys.platform != "win32" or text.startswith("/"):
        return text.replace("\\", "/")
    drive, rest = text[:2].lower(), text[2:].replace("\\", "/")
    prefix = os.environ.get("WINEPREFIX", "").replace("\\", "/")
    return rest if drive == "z:" else f"{prefix.removeprefix('Z:')}/dosdevices/{drive}{rest}" if prefix else subprocess.run(
        ["winepath", "-u", text], capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW).stdout.strip()


def seen(name):
    """The other way: how this server opens a file of Linux"""
    return Path(f"Z:{name}" if sys.platform == "win32" and str(name).startswith("/") else name)


def which(*names):
    """The first of these programs that Linux has, by its Linux name, or None. linux/aurora.sh passes the PATH of Linux on, because Wine hides it"""
    folders = [f for f in os.environ.get("AURORA_PATH", "").split(":") if f.startswith("/")] or PLACES
    return next((f"{folder}/{name}" for name in names for folder in dict.fromkeys((*folders, *PLACES)) if seen(f"{folder}/{name}").is_file()), None)


def script(place):
    """What the user runs, such as upscaler/setup: on Linux the .sh, else the .cmd"""
    return str(HOME / f"{place}.{'sh' if here() else 'cmd'}")


def begin(command):
    """Starts a program of Linux by its Linux name and doesn't look after it"""
    call = [str(part) for part in command]
    if sys.platform == "win32":  # start.exe lies in one of two places, by the age of the Wine
        windows = Path(os.environ.get("SystemRoot") or r"C:\windows")
        call = [str(next((path for path in (windows / "command" / "start.exe", windows / "system32" / "start.exe") if path.is_file()), "start")), "/unix", *call]
    return subprocess.Popen(call, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)


class Program:
    """A running program of Linux. most: after so many seconds it is ended in any case, also when this server is gone"""
    def __init__(self, command, cwd=None, most=900):
        allowed.TEMP.mkdir(parents=True, exist_ok=True)
        self.command, self.folder = [str(part) for part in command], Path(tempfile.mkdtemp(prefix="outside_", dir=allowed.TEMP))
        self.code = None  # stays known after kill() took the folder away
        (self.folder / "call").write_bytes(b"".join(part.encode() + b"\0" for part in (name_of(cwd or HOME), str(int(most)), *self.command)))
        self.starter = begin(["/bin/bash", name_of(SCRIPT), name_of(self.folder)])

    def poll(self):
        """Its exit code, or None while it runs"""
        self.starter.poll()
        if self.code is None:
            with contextlib.suppress(OSError, ValueError):
                self.code = int((self.folder / "code").read_text())
        return self.code

    def wait(self, timeout):
        until = time.time() + timeout
        while (code := self.poll()) is None:
            if time.time() > until:
                raise subprocess.TimeoutExpired(self.command, timeout)
            time.sleep(0.05)
        return code

    def kill(self):
        """Ends it and all it started, and takes the folder away"""
        (self.folder / "stop").touch()
        try:
            self.wait(60)  # it has ended within a second, unless the computer is very busy: then the folder must not stay behind
        except subprocess.TimeoutExpired:
            return  # outside.sh may still write there
        shutil.rmtree(self.folder, ignore_errors=True)

    def said(self, name):
        try:
            return (self.folder / name).read_text("utf-8", "replace")
        except OSError:
            return ""


def run(command, timeout=900, cwd=None):
    """Like subprocess.run with its output as text. The names of files in the command are those of Linux: name_of"""
    program = Program(command, cwd, timeout)
    try:
        code = program.wait(timeout + 10)
        if code == 124:
            raise subprocess.TimeoutExpired(program.command, timeout)
        return subprocess.CompletedProcess(program.command, code, program.said("out"), program.said("err"))
    finally:
        program.kill()
