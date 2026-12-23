"""Dump node tree + light values of a binary NWN mdl."""
import struct
import sys

b = open(sys.argv[1], "rb").read()
BASE = 12
u32 = lambda o: struct.unpack_from("<I", b, BASE + o)[0]
f32 = lambda o: struct.unpack_from("<f", b, BASE + o)[0]
cstr = lambda o, n: b[BASE + o:BASE + o + n].split(b"\0")[0].decode("latin1")

print("model:", cstr(8, 64), "nodes:", u32(76))
mh = 0x70 - 0
# model header fields after geometry header (size 0x70)
print("classification byte:", b[BASE + 0x70 + 2], "fog:", b[BASE + 0x70 + 3])
print("bbox:", [round(f32(0x70 + 20 + i * 4), 3) for i in range(6)] if False else "")
print("animscale/supermodel:", cstr(0xA8 + 0, 64) if False else "")

CTRL = {8: "position", 20: "orientation", 36: "scale", 76: "color", 88: "radius",
        100: "shadowradius", 112: "verticaldisplacement", 140: "multiplier"}


def ctrls(o):
    koff, kcnt = u32(o + 84), u32(o + 88)
    doff = u32(o + 96)
    out = {}
    for i in range(kcnt):
        ko = koff + i * 12
        t, rows = struct.unpack_from("<Ih", b, BASE + ko)
        kstart, dstart, cols = struct.unpack_from("<HHB", b, BASE + ko + 6)
        vals = [round(struct.unpack_from("<f", b, BASE + doff + (dstart + j) * 4)[0], 4) for j in range(max(cols, 1))]
        out[CTRL.get(t, t)] = vals
    return out


def walk(o, depth=0):
    name = cstr(o + 32, 32)
    flags = u32(o + 108)
    extra = ""
    if flags & 0x2:
        l = o + 112
        vals = [u32(l + 64 + i * 4) for i in range(7)]
        extra = " LIGHT flare=%g prio/ambient/dynamic/affect/shadow/genflare/fade=%s" % (f32(l), vals)
    elif flags & 0x20:
        t = o + 112
        extra = " MESH"
    print("  " * depth + f"{name} flags={flags:#x} {ctrls(o)}{extra}")
    coff, ccnt = u32(o + 72), u32(o + 76)
    for i in range(ccnt):
        walk(u32(coff + i * 4), depth + 1)


walk(u32(72))
