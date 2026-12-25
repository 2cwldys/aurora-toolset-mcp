"""What can be measured at the running toolset when it stumbles: how full its memory is, which other programs sit in it, and how old it is. It is only for the
explanation, so it says nothing rather than fail."""
import ctypes
import re
import struct
import time
from ctypes import wintypes

GUESTS = (  # programs that put a part of themselves into others to draw over them, by the name of that part
    (r"discord", "Discord", True), (r"^(logi|lghub|lgs|lcore)", "Logitech's game integration", True), (r"^gameoverlayrenderer", "Steam's overlay", False), (r"^rtsshooks", "RivaTuner or MSI Afterburner", False),
    (r"graphics-hook", "OBS' game capture", False), (r"^medal", "Medal", False), (r"^(ow|overwolf)", "Overwolf", False), (r"^nvspcap", "NVIDIA's overlay", False), (r"reshade", "ReShade", False),
    (r"^(fraps|bdcam|dxtory|xsplit|action_x86)", "a program that records the screen", False))  # True: known to break the toolset, see https://nwn.wiki/x/Q4NGAg


class Region(ctypes.Structure):
    _fields_ = [("base", ctypes.c_ulonglong), ("begins", ctypes.c_ulonglong), ("protect", wintypes.DWORD), ("part", wintypes.WORD), ("size", ctypes.c_ulonglong), ("state", wintypes.DWORD),
                ("now", wintypes.DWORD), ("type", wintypes.DWORD)]


def opened(pid, do, usual):
    """do(kernel32, handle of the process), which is only read"""
    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        handle = kernel.OpenProcess(0x0410, False, pid)  # ask about it, and read
    except (AttributeError, OSError):
        return usual
    if not handle:
        return usual
    try:
        return do(kernel, wintypes.HANDLE(handle))
    except (AttributeError, OSError, ValueError):
        return usual
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))


def memory(pid, most=0x7FFF0000):
    """(MB in use, MB of the largest free piece) of the 2 GB that a 32-bit program has, or None"""
    def look(kernel, handle):
        kernel.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_ulonglong, ctypes.POINTER(Region), ctypes.c_size_t]
        kernel.VirtualQueryEx.restype = ctypes.c_size_t
        at, used, largest, one = 0, 0, 0, Region()
        while at < most and kernel.VirtualQueryEx(handle, at, ctypes.byref(one), ctypes.sizeof(one)) and one.size:
            size = min(one.size, most - at)
            if one.state == 0x10000:  # free
                largest = max(largest, size)
            else:
                used += size
            at = one.base + one.size
        return (used >> 20, largest >> 20) if at else None
    return opened(pid, look, None)


def full(pid):
    """What to say if there is hardly any memory left, or \"\""""
    room = memory(pid)
    return f"it uses {room[0] / 1024:.1f} of the 2 GB that an old 32-bit program like this can have, and the largest free piece is {room[1]} MB" if room and (room[0] > 1650 or room[1] < 90) else ""


def parts(pid):
    """The names of all .dll files that are loaded in a 32-bit program"""
    def look(kernel, handle):
        windows, many, needed = ctypes.WinDLL("psapi"), (wintypes.HMODULE * 1024)(), wintypes.DWORD()
        if not windows.EnumProcessModulesEx(handle, many, ctypes.sizeof(many), ctypes.byref(needed), 1):
            return []
        name, out = ctypes.create_unicode_buffer(260), []
        for part in many[:min(needed.value // ctypes.sizeof(wintypes.HMODULE), 1024)]:
            if windows.GetModuleBaseNameW(handle, wintypes.HMODULE(part), name, 260):
                out.append(name.value)
        return out
    return opened(pid, look, [])


def guests(names):
    """[(program, whether it is known to break the toolset)] among the names of parts"""
    return [(who, bad) for looks, who, bad in GUESTS if any(re.search(looks, name, re.I) for name in names)]


def built(program):
    """The day a program was built, as 2025-10-06, or \"\""""
    try:
        with open(program, "rb") as file:
            head = file.read(4096)
        return time.strftime("%Y-%m-%d", time.gmtime(struct.unpack_from("<I", head, struct.unpack_from("<I", head, 0x3C)[0] + 8)[0]))
    except (OSError, struct.error, ValueError, TypeError):
        return ""
