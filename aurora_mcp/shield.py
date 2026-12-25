"""Keeps the toolset away from the user's pointer and focus.

The toolset now and then moves the real pointer to the middle of the screen and pulls itself to the front. In the copy
that we start, those few Windows calls are made to answer "done" without doing anything. When it asks where the pointer
is, it is told where the agent's own cursor is, so its menus open there and not at the user's mouse. When it asks which
window is under a point, it is told its own one there, so dropping an item works even while other windows cover it. While
the agent acts, it is told that exactly the agent's shift, ctrl and alt are down, whatever the user is typing elsewhere. In fast mode it doesn't
wait for the screen while it works, and a script is pasted from a clipboard that only the toolset sees, for that moment: the user's own is never touched. This changes only the memory of that running toolset, never a file, and is gone when it closes.
"""
import ctypes
import struct
import time
from ctypes import wintypes

# Windows call -> bytes of arguments it takes off the stack
CALLS = {"SetCursorPos": 8, "SetPhysicalCursorPos": 8, "ClipCursor": 4, "SetForegroundWindow": 4}
ASK = "GetCursorPos"
UNDER = "WindowFromPoint"
KEYS = "GetKeyState"
START = b"\x8b\xff\x55\x8b\xec"  # how Windows begins such a call; these five bytes can be moved safely
SHOW = "SwapBuffers"  # shows a finished picture of the view, and waits for the screen to do so
CLOCK, CLOCK_STEP = 0x7FFE0320, 0x7FFE0004  # Windows keeps its clock here in every program, and beside it how long one tick is
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
for _call in (kernel32.ReadProcessMemory, kernel32.WriteProcessMemory):
    _call.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                      ctypes.POINTER(ctypes.c_size_t)]
kernel32.VirtualProtectEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD,
                                      ctypes.POINTER(wintypes.DWORD)]
kernel32.FlushInstructionCache.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t]
psapi.EnumProcessModulesEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                                       ctypes.POINTER(wintypes.DWORD), wintypes.DWORD]
psapi.GetModuleBaseNameW.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.LPWSTR, wintypes.DWORD]


def answer(argument_bytes):
    """mov eax, 1 / ret n: say it worked, and do nothing."""
    return b"\xb8\x01\x00\x00\x00\xc2" + struct.pack("<H", argument_bytes)


class Memory:
    def __init__(self, pid):
        self.handle = kernel32.OpenProcess(0x0438, False, pid)  # query, read, write, change protection
        if not self.handle:
            raise RuntimeError("Windows doesn't allow it")

    def close(self):
        kernel32.CloseHandle(self.handle)

    def read(self, at, size):
        buf = ctypes.create_string_buffer(size)
        if not kernel32.ReadProcessMemory(self.handle, at, buf, size, None):
            raise RuntimeError("could not read the toolset's memory")
        return buf.raw

    def patch(self, at, code):
        old = wintypes.DWORD()
        if not kernel32.VirtualProtectEx(self.handle, at, len(code), 0x80, ctypes.byref(old)):  # private copy
            raise RuntimeError("could not change the toolset's memory")
        try:
            kernel32.WriteProcessMemory(self.handle, at, code, len(code), None)
        finally:
            kernel32.VirtualProtectEx(self.handle, at, len(code), old.value, ctypes.byref(old))
        kernel32.FlushInstructionCache(self.handle, at, len(code))
        if self.read(at, len(code)) != code:
            raise RuntimeError("the change didn't hold")

    def library(self, wanted="user32.dll"):
        """Where a 32-bit library sits in the toolset, or None while it is still starting. Without a name: the toolset itself"""
        found, needed = (ctypes.c_void_p * 512)(), wintypes.DWORD()
        if not psapi.EnumProcessModulesEx(self.handle, found, ctypes.sizeof(found), ctypes.byref(needed), 1):
            return None
        for module in found[:needed.value // ctypes.sizeof(ctypes.c_void_p)]:
            name = ctypes.create_unicode_buffer(260)
            psapi.GetModuleBaseNameW(self.handle, module, name, 260)
            if wanted in ("", name.value.lower()):
                return module
        return None

    def exports(self, base):
        head = self.read(base, 4096)
        pe = struct.unpack_from("<I", head, 0x3C)[0]
        if struct.unpack_from("<H", head, pe + 24)[0] != 0x10B:
            raise RuntimeError("this isn't the 32-bit toolset")
        table = struct.unpack_from("<I", head, pe + 24 + 96)[0]
        count, functions, names, ordinals = struct.unpack("<IIII", self.read(base + table + 24, 16))
        addresses = struct.unpack(f"<{count}I", self.read(base + names, count * 4))
        order = struct.unpack(f"<{count}H", self.read(base + ordinals, count * 2))
        out = {}
        for index, at in enumerate(addresses):
            name = self.read(base + at, 40).split(b"\0")[0].decode("latin1")
            if name in CALLS or name in (ASK, UNDER, KEYS):
                out[name] = base + struct.unpack("<I", self.read(base + functions + 4 * order[index], 4))[0]
        return out


    def slot(self, call):
        """Where the toolset itself keeps the address of a Windows call that it uses, or None"""
        base = self.library("")
        head = self.read(base, 4096)
        pe = struct.unpack_from("<I", head, 0x3C)[0]
        library = base + struct.unpack_from("<I", head, pe + 24 + 104)[0]
        while True:
            names, _, _, called, addresses = struct.unpack("<5I", self.read(library, 20))
            if not called:
                return None
            for index in range(5000):
                name = struct.unpack("<I", self.read(base + names + 4 * index, 4))[0]
                if not name:
                    break
                if not name >> 31 and self.read(base + name + 2, len(call) + 1) == call.encode() + b"\0":  # others have only a number
                    return base + addresses + 4 * index
            library += 20

    def spare_room(self, base, size):
        """Unused zero bytes at the end of the library's code, which nothing else ever reads."""
        head = self.read(base, 4096)
        pe = struct.unpack_from("<I", head, 0x3C)[0]
        sections, extra = struct.unpack_from("<H", head, pe + 6)[0], struct.unpack_from("<H", head, pe + 20)[0]
        for index in range(sections):
            name, length, start = struct.unpack_from("<8sII", head, pe + 24 + extra + 40 * index)
            if name.rstrip(b"\0") == b".text":
                end = base + start + length
                at = (end + 15) // 16 * 16
                if at + size <= (end + 4095) // 4096 * 4096 and not any(self.read(at, size)):
                    return at
        return None


def tell_position(spot):
    """The replacement for GetCursorPos: copy the two numbers at spot into the caller's POINT."""
    return (b"\x8b\x44\x24\x04" + b"\x8b\x0d" + struct.pack("<I", spot) + b"\x89\x08"
            + b"\x8b\x0d" + struct.pack("<I", spot + 4) + b"\x89\x48\x04" + answer(4))


def tell_window(spot):
    """The replacement for WindowFromPoint: mov eax, [window kept beside the position] / ret 8."""
    return b"\xa1" + struct.pack("<I", spot + 8) + b"\xc2\x08\x00"


def tell_keys(at, spot, call):
    """The replacement for GetKeyState, placed at `at`: for shift, ctrl and alt what the agent says (0x80 down, 1 up),
    and while it says nothing (0), and for other keys, what Windows says."""
    ours = (b"\x8b\x44\x24\x04\x83\xe8\x10\x83\xf8\x03\x73\x13"  # key - 16; 3 or more: ask Windows
            + b"\x80\xb8" + struct.pack("<I", spot + 12) + b"\x00\x74\x0a"  # 0: ask Windows
            + b"\x0f\xbe\x80" + struct.pack("<I", spot + 12) + b"\xc2\x04\x00")  # that byte is the answer
    return ours + START + b"\xe9" + struct.pack("<i", call - (at + len(ours) + 5))


def show_fewer(spot):
    """The replacement for SwapBuffers. Until the time at spot it says "done" at once, except at every fourth tick of the clock: then, and at any other
    time, the real call shows the picture. Its address is kept behind the time."""
    return (b"\xa1" + struct.pack("<I", CLOCK) + b"\xa8\x03\x74\x10\x2b\x05" + struct.pack("<I", spot) + b"\x79\x08"
            + answer(4) + b"\xff\x25" + struct.pack("<I", spot + 4))


class Pace:
    """The toolset shows a new picture after all it does, and each time waits for the screen: 60 times a second. In a hurry it doesn't, and answers
    ten times as fast. The hurry ends by itself, so nothing is left of it if the agent is gone."""
    def __init__(self, pid):
        self.pid, memory = pid, Memory(pid)
        try:
            slot = memory.slot(SHOW)
            real = memory.read(slot, 4) if slot else b""
            if not real:
                raise RuntimeError("this toolset shows its pictures in another way")
            code = struct.unpack("<I", real)[0]
            if memory.read(code, 5) == b"\xa1" + struct.pack("<I", CLOCK):  # by an earlier session
                self.spot = code - 8
                return
            self.spot = memory.spare_room(memory.library("gdi32.dll"), 48)
            if not self.spot:
                raise RuntimeError("no room for it")
            memory.patch(self.spot, struct.pack("<I", self.ticks()) + real)
            memory.patch(self.spot + 8, show_fewer(self.spot))
            memory.patch(slot, struct.pack("<I", self.spot + 8))  # last, once all is in place
        finally:
            memory.close()

    @staticmethod
    def ticks(seconds=0):
        now, step = (ctypes.c_uint32.from_address(at).value for at in (CLOCK, CLOCK_STEP))
        return now + int(seconds * 1000 * 2 ** 24 / step) & 0xFFFFFFFF

    def hurry(self, seconds):
        memory = Memory(self.pid)
        try:
            memory.patch(self.spot, struct.pack("<I", self.ticks(seconds)))
        finally:
            memory.close()


PASTE = {"OpenClipboard": 4, "CloseClipboard": 0, "IsClipboardFormatAvailable": 4, "GetClipboardData": 4}  # Windows call -> bytes of its arguments
UNICODE = 13  # the number of plain text on the clipboard


def lend_text(spot, call, real):
    """The replacement for a call about the clipboard. Until the time at spot it answers for the agent's text, whose address stands behind the time: opened, there is
    text, here it is. In the four bytes before the text it counts how often that was taken. At any other time the call whose address is kept at real does it."""
    ours = answer(PASTE[call]) if call != "GetClipboardData" else (
        b"\x31\xc0\x83\x7c\x24\x04" + bytes([UNICODE]) + b"\x75\x08\xa1" + struct.pack("<I", spot + 4) + b"\xff\x40\xfc" + b"\xc2\x04\x00")
    return b"\xa1" + struct.pack("<I", CLOCK) + b"\x2b\x05" + struct.pack("<I", spot) + b"\x79" + bytes([len(ours)]) + ours + b"\xff\x25" + struct.pack("<I", real)


class Pasteboard:
    """A clipboard that only the toolset sees, for the moment in which it pastes a text of the agent. The user may copy and paste elsewhere meanwhile."""
    def __init__(self, pid):
        self.pid, memory = pid, Memory(pid)
        try:
            slots = {call: memory.slot(call) for call in PASTE}
            if not all(slots.values()):
                raise RuntimeError("this toolset asks for the clipboard in another way")
            real = {call: memory.read(at, 4) for call, at in slots.items()}
            first = struct.unpack("<I", real["OpenClipboard"])[0]
            if memory.read(first, 7) == b"\xa1" + struct.pack("<I", CLOCK) + b"\x2b\x05":  # by an earlier session
                self.spot = struct.unpack("<I", memory.read(first + 7, 4))[0]
                return
            rooms = (memory.spare_room(base, 176) for name in ("comctl32.dll", "oleaut32.dll", "advapi32.dll") if (base := memory.library(name)))
            self.spot = next(filter(None, rooms), None)
            if not self.spot:
                raise RuntimeError("no room for it")
            memory.patch(self.spot, struct.pack("<II", Pace.ticks(), 0) + b"".join(real.values()))
            at, places = self.spot + 8 + 4 * len(real), {}
            for n, call in enumerate(PASTE):
                places[call], code = at, lend_text(self.spot, call, self.spot + 8 + 4 * n)
                memory.patch(at, code)
                at += (len(code) + 3) // 4 * 4
            for call, place in places.items():
                memory.patch(slots[call], struct.pack("<I", place))  # last, once all is in place
        finally:
            memory.close()

    def lend(self, text, seconds):
        """text: the address in the toolset where it begins"""
        memory = Memory(self.pid)
        try:
            memory.patch(self.spot, struct.pack("<II", Pace.ticks(seconds), text))
        finally:
            memory.close()


class OwnCursor:
    """The agent's cursor position and held keys, as the toolset sees them."""
    holds_keys = False

    def __init__(self, pid, spot):
        self.pid, self.spot = pid, spot

    def set(self, x, y, window=0):
        memory = Memory(self.pid)
        try:
            memory.patch(self.spot, struct.pack("<iiI", int(x), int(y), window & 0xFFFFFFFF))
        finally:
            memory.close()


    def hold(self, keys):
        """Which of shift, ctrl and alt the agent holds down now. None: the real keys count again."""
        if self.holds_keys:
            memory = Memory(self.pid)
            try:
                memory.patch(self.spot + 12, bytes(0 if keys is None else 0x80 if key in keys else 1
                                                    for key in ("shift", "ctrl", "alt")))
            finally:
                memory.close()


def shield(pid, wait=10):
    """-> (the calls that are now harmless, the toolset's own cursor or None). Raises if nothing could be changed."""
    memory = Memory(pid)
    try:
        deadline = time.time() + wait
        while not (base := memory.library()):
            if time.time() > deadline:
                raise RuntimeError("the toolset didn't start in time")
            time.sleep(0.01)
        calls = memory.exports(base)
        own, ask, under, keys = None, calls.pop(ASK, None), calls.pop(UNDER, None), calls.pop(KEYS, None)
        for name, at in calls.items():
            memory.patch(at, answer(CALLS[name]))
        first = memory.read(ask, 5) if ask else b""
        if first[:1] == b"\xe9":  # shielded before, by an earlier session: find its place again
            code = ask + 5 + struct.unpack("<i", first[1:])[0]
            own = OwnCursor(pid, code - 16)
        elif ask and (room := memory.spare_room(base, 128)):
            own = OwnCursor(pid, room)
            memory.patch(room, bytes(16))
            memory.patch(room + 16, tell_position(room))
            memory.patch(ask, b"\xe9" + struct.pack("<i", room + 16 - ask - 5))  # last, once all is in place
        if own and under:
            memory.patch(under, tell_window(own.spot))
        if own and keys:
            began, code = memory.read(keys, 5), own.spot + 64
            if began == START and not any(memory.read(code, 48)):
                memory.patch(code, tell_keys(code, own.spot, keys))
                memory.patch(keys, b"\xe9" + struct.pack("<i", code - keys - 5))
                own.holds_keys = True
            elif began == b"\xe9" + struct.pack("<i", code - keys - 5):  # by an earlier session
                own.holds_keys = True
                own.hold(None)
        return sorted(calls), own
    finally:
        memory.close()
