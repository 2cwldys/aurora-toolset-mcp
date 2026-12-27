"""Our own copy of Ollama, the program that runs the model. Everything stays in the folder ollama/ beside this file:

    ollama/program    Ollama itself, unpacked from its official release; nothing is installed into Windows
    ollama/models     the models
    ollama/home       what Ollama would otherwise write into your user folder

It runs without a window, only while the agent does, and only this computer can reach it. Deleting the folder removes everything.
On Linux, linux/aurora.sh does the same with Ollama's Linux release.
"""
import contextlib
import hashlib
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent / "aurora_mcp"))
import turns  # noqa: E402  (how much of the processor the model may use)

HOME = Path(os.environ.get("AURORA_OLLAMA_HOME") or Path(__file__).resolve().parent / "ollama")  # several copies of the project can share one: its models are large
VERSION = "0.40.25"  # with its files and checksums below; linux/aurora.sh has its own
SITE = f"https://github.com/ollama/ollama/releases/download/v{VERSION}/"
FILES = {"ollama-windows-amd64.zip": (1808745969, "200af8fb0c11526e1f35fff6302edd18908e571da77d30a228eeed49a73b0ec1")}
AMD = {"ollama-windows-amd64-rocm.zip": (343002051, "454aafac3ede86b169ba262ca9e845991fd2e3830cfe83e3e7e54f5902dca9bf")}
UNPACKED = 2.5  # times the download, at most: the archive and the files side by side
GB = 1e9


class Problem(Exception):
    """Something the user can fix. Shown without a traceback."""


class NotThere(Problem):
    """No Ollama answers, or it has not this model: both can be downloaded"""


def cards():
    """[(name, GB of its own memory)] of the graphics cards a model can run on. Built-in graphics are left out."""
    if told := os.environ.get("AURORA_GPU_GB"):  # from linux/aurora.sh, because Wine can't tell
        return [("graphics card", float(told))]
    if sys.platform != "win32":
        return []
    import winreg
    found = []
    with contextlib.suppress(OSError), winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}") as kinds:
        for number in range(32):
            with contextlib.suppress(OSError, TypeError, ValueError), winreg.OpenKey(kinds, f"{number:04}") as card:
                name = winreg.QueryValueEx(card, "DriverDesc")[0]
                if "NVIDIA" in name or "Radeon RX" in name or "Radeon Pro" in name:
                    found.append((name, int(winreg.QueryValueEx(card, "HardwareInformation.qwMemorySize")[0]) / 2 ** 30))
    return sorted(set(found), key=lambda c: -c[1])


def program():
    return HOME / "program" / "ollama.exe"


def installed():
    return program().is_file()


def wanted():
    """The files to download: {name: (size, checksum)}"""
    return {**FILES, **(AMD if any("Radeon" in name for name, _ in cards()) else {})}


def to_download():
    """GB still to get for Ollama itself."""
    return 0 if installed() else sum(size for size, _ in wanted().values()) / GB


def room(needed, place=None):
    """Stop before a download that wouldn't fit on the disk."""
    place = place or HOME.parent
    free = shutil.disk_usage(place).free / GB
    if free < needed + 2:
        raise Problem(f"This needs about {needed + 2:.0f} GB on the disk of {place}, and {free:.0f} GB is free.")


told = None  # who shows how far something is, instead of the console: told(its name, bytes done, bytes in all or 0, words)


def large(size):
    return f"{size / GB:.1f} GB" if size >= 0.95 * GB else f"{size / 1e6:.0f} MB" if size >= 0.95e6 else f"{size / 1e3:.0f} KB"


def bar(name, done, total, words=""):
    if told:
        return told(name, done, total, words)
    print(f"\r  {name}: {f'{done / total:4.0%} of {large(total)}' if total else words[:60]:<60}", end="", flush=True)


def download(name, size, checksum, site=SITE, home=None, tells=None):
    """One file, checked. Goes on where an earlier try stopped. -> its path"""
    folder, tells = (home or HOME) / "download", tells or bar
    folder.mkdir(parents=True, exist_ok=True)
    path, tries, shown = folder / name, 0, 0.0
    while (have := path.stat().st_size if path.exists() else 0) < size:
        request = urllib.request.Request(site + name, headers={"Range": f"bytes={have}-"} if have else {})
        try:
            with urllib.request.urlopen(request, timeout=60) as answer, path.open("ab" if answer.status == 206 else "wb") as out:
                while block := answer.read(1 << 20):
                    out.write(block)
                    if time.monotonic() - shown > 0.5:
                        shown = time.monotonic()
                        tells(name, out.tell(), size)
        except (urllib.error.URLError, OSError) as err:
            reason = getattr(err, "reason", err)
        else:
            reason = "the connection ended early"
        tries = 0 if path.exists() and path.stat().st_size > have else tries + 1
        if tries >= 4:
            raise Problem(f"{name} can't be downloaded: {reason}. Run this again to go on from here.")
        if tries:
            time.sleep(tries)
    tells(name, size, size)
    print()
    with path.open("rb") as file:
        kind, _, wanted = checksum.rpartition(":")
        known = hashlib.sha1(b"blob %d\0" % size, usedforsecurity=False) if kind == "git" else hashlib.sha256()  # "git:..": the number that GitHub gives a file, for a project that tells no other
        whole = hashlib.file_digest(file, lambda: known).hexdigest() == wanted
    if not whole:
        path.unlink()
        raise Problem(f"{name} was damaged on the way, so it was deleted. Run this again.")
    return path


def fetched(home, files, site, what, tells=None):
    """Downloads these archives and unpacks all of them into home/program. files: {name: (size, checksum)}. What was there stays until all of the new is ready"""
    room(sum(size for size, _ in files.values()) / GB * UNPACKED, home.parent)
    archives = [download(name, *facts, site, home, tells) for name, facts in files.items()]
    (tells or bar)(what, 0, 0, "is being unpacked")
    print()
    fresh = home / "program.partial"
    shutil.rmtree(fresh, ignore_errors=True)
    for archive in archives:
        with zipfile.ZipFile(archive) as packed:
            packed.extractall(fresh)
    shutil.rmtree(home / "program", ignore_errors=True)
    fresh.rename(home / "program")
    shutil.rmtree(home / "download", ignore_errors=True)


def install():
    """Get Ollama into the project folder, if it isn't there."""
    if installed():
        return
    if sys.platform != "win32":
        raise Problem("On Linux use: linux/aurora.sh setup-ollama")
    fetched(HOME, wanted(), SITE, "Ollama")
    if not installed():
        raise Problem("Ollama's archive has no ollama.exe. Please report this.")


def remove():
    """Delete our Ollama and all its models. -> GB freed"""
    size = sum(f.stat().st_size for f in HOME.rglob("*") if f.is_file()) / GB if HOME.exists() else 0
    if HOME.exists():
        try:
            shutil.rmtree(HOME)
        except OSError as err:
            raise Problem(f"Not everything could be deleted. Close the agent and run this again. ({err})") from err
    return size


def tied(process):
    """End the process, and whatever it started, when this one ends for any reason. Keep what this returns."""
    import win32api
    import win32job
    job = win32job.CreateJobObject(None, "")
    limits = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
    limits["BasicLimitInformation"]["LimitFlags"] = win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, limits)
    handle = win32api.OpenProcess(0x0101, False, process.pid)  # may end it, may put it in a job
    win32job.AssignProcessToJobObject(job, handle)
    return job


def environment(port):
    keep = {k: v for k, v in os.environ.items() if not k.upper().startswith("OLLAMA_")}
    return {**keep, "OLLAMA_HOST": f"127.0.0.1:{port}", "OLLAMA_MODELS": str(HOME / "models"), "OLLAMA_NO_CLOUD": "1",
            "USERPROFILE": str(HOME / "home")}


def address():
    """Where our Ollama answers already because somebody else uses it, or "". A second one would load the model a second time"""
    with contextlib.suppress(OSError, ValueError):
        host = (HOME / "address").read_text("utf-8").strip()
        if re.fullmatch(r"http://127\.0\.0\.1:\d{2,5}", host):
            urllib.request.urlopen(f"{host}/api/version", timeout=2).close()
            return host
    return ""


@contextlib.contextmanager
def running():
    """Our Ollama, for as long as this lasts. -> its address"""
    for folder in ("models", "home"):
        (HOME / folder).mkdir(parents=True, exist_ok=True)
    with socket.socket() as spare:
        spare.bind(("127.0.0.1", 0))
        port = spare.getsockname()[1]
    host, log = f"http://127.0.0.1:{port}", HOME / "ollama.log"
    with log.open("wb") as out:
        process = subprocess.Popen([str(program()), "serve"], cwd=HOME, env=environment(port), stdin=subprocess.DEVNULL, stdout=out,
                                   stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    job, there = None, HOME / "address"
    try:
        turns.cap(process, turns.limits(turns.MODEL).percent)
        job = tied(process)
        until = time.monotonic() + 60
        while True:
            with contextlib.suppress(OSError):
                urllib.request.urlopen(host + "/api/version", timeout=5).close()
                break
            if process.poll() is not None or time.monotonic() > until:
                raise Problem(f"Ollama didn't start. Its messages are in {log}")
            time.sleep(0.1)
        there.write_text(host, "utf-8")
        yield host
    finally:
        with contextlib.suppress(OSError):
            if there.read_text("utf-8") == host:  # else another one is open, too
                there.unlink()
        if job:
            import win32job
            win32job.TerminateJobObject(job, 0)
        else:
            process.kill()
        process.wait(10)
