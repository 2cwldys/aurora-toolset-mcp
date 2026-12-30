"""The memory of the graphics card, which the local model, the painter and the voices share. Two that don't fit side by side make each other crawl, so they take turns. Where both have room they stay, and nobody
waits for the other one to be loaded again. What a work needs nobody can know beforehand: it is measured each time it has the card for itself, and remembered. Engine.

    memory()                        (GB used, GB there) of the largest NVIDIA card just now, or None if nobody can say
    room_for(needs, crowded)        whether so many GB still fit beside all that is there, with enough to spare
    with at_work(name, does, beside=...) as work:      the others learn of it: who works on the card, at what, and whether the local model may stay meanwhile
    work.peak                       afterwards: GB that it used at most
    now()                           what is written there, or None: {name, does, beside}. The window of our own toolset reads the same file: toolset/agents.mjs"""
import ctypes
import json
import os
import sys
import threading
import time
from pathlib import Path

import turns

SPARE = 3.0   # GB that have to stay free beside everything: Windows gives programs not all of the card. With 1.4 left of 16 the painter crawled until the driver cut it off, with 2.4 it took twice as long
OFTEN = 0.2   # seconds between two looks at the memory
SIGN = 5      # seconds between two signs of life
GONE = 30     # whoever gave none for so long has fallen


class Memory(ctypes.Structure):
    _fields_ = [("all", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]


def memory(library=[]):
    """(GB used, GB there) of the largest NVIDIA card, or None. Asked of its driver itself, so nothing has to be started for it"""
    if sys.platform != "win32":
        return None
    try:
        if not library:
            library.append(ctypes.WinDLL(os.path.expandvars(r"%SystemRoot%\System32\nvml.dll")))
            library[0].nvmlInit_v2()
        nvml, number, found = library[0], ctypes.c_uint(0), []
        nvml.nvmlDeviceGetCount_v2(ctypes.byref(number))
        for card in range(number.value):
            handle, its = ctypes.c_void_p(), Memory()
            if nvml.nvmlDeviceGetHandleByIndex_v2(card, ctypes.byref(handle)) == 0 and nvml.nvmlDeviceGetMemoryInfo(handle, ctypes.byref(its)) == 0:
                found.append((its.used / 2**30, its.all / 2**30))
        return max(found, key=lambda one: one[1], default=None)
    except (OSError, AttributeError):
        return None


def room_for(needs, crowded=0):
    """Whether so many GB still fit beside all that is there. If nobody can say how full the card is, they don't. crowded: GB that were left over once when two were in each other's way: it has to be more"""
    now = memory()
    return bool(now and needs) and now[1] - now[0] - needs >= max(SPARE, crowded + 0.5 if crowded else 0)


def became_free(size, before, patience=10):
    """Waits until a model of so many GB has left -> whether it was seen to go. It is told that it is gone a moment before its memory is. before: what memory() said when it was still there"""
    until = time.monotonic() + patience
    while before and time.monotonic() < until:
        if (now := memory()) and before[0] - now[0] >= size * 0.8:
            return True
        time.sleep(OFTEN)
    return False


def who_needs_it():
    """Those for whom a local model has to wait: whoever stands in the line for the card, or says that they work there -> their names. Nobody, if whoever works there has seen that both have room"""
    busy = now()
    if not busy:
        return turns.others(turns.CARD)
    return [] if busy.get("beside") else turns.others(turns.CARD) or [busy["name"]]


def file():
    return turns.main_folder() / "aurora_mcp" / "agent_data" / "agents" / "card.json"


def now():
    """Who works on the card, or None. A file that nobody has written anew for a while belongs to a program that fell"""
    try:
        about = json.loads(file().read_text("utf-8"))
        return about if time.time() - about["at"] < GONE else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


class at_work:  # noqa: N801  it reads as words: with graphics.at_work(...)
    """name: who works, "The painter". does: at what, in plain words. beside: the local model may stay loaded meanwhile, for both have room"""
    def __init__(self, name, does, beside=False):
        self.about, self.over, self.peak = {"name": name, "does": " ".join(does.split())[:160], "beside": bool(beside)}, threading.Event(), None

    def writes(self):
        try:
            (its := file()).parent.mkdir(parents=True, exist_ok=True)
            part = Path(f"{its}.{os.getpid()}.partial")
            part.write_text(json.dumps(self.about | {"at": time.time()}), "utf-8")
            os.replace(part, its)
        except OSError:  # somebody is just reading it. The next sign of life comes soon
            pass

    def __enter__(self):
        self.writes()
        self.began = self.most = (memory() or (None,))[0]
        self.thread = threading.Thread(target=self.looks, daemon=True, name="card")
        self.thread.start()
        return self

    def looks(self):
        signed = time.monotonic()
        while not self.over.wait(OFTEN):
            if self.began is not None and (used := memory()):
                self.most = max(self.most, used[0])
            if time.monotonic() - signed >= SIGN:
                signed = time.monotonic()
                self.writes()

    def __exit__(self, *_):
        self.over.set()
        self.thread.join(10)
        self.peak = None if self.began is None else round(self.most - self.began, 2)
        try:
            file().unlink()
        except OSError:
            pass
