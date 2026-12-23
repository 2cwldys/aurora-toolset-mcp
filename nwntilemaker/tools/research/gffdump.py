"""Print a GFF V3.2 file as a tree (enough for ITP palettes)."""
import struct
import sys

d = open(sys.argv[1], "rb").read()
h = struct.unpack_from("<4s4s12I", d, 0)
print(h[0], h[1])
so, sc, fo, fc, lo, lc, fdo, fdc, fio, fic, lio, lic = h[2:]
labels = [d[lo + i * 16:lo + i * 16 + 16].rstrip(b"\0").decode() for i in range(lc)]
T = {0: "BYTE", 1: "CHAR", 2: "WORD", 3: "SHORT", 4: "DWORD", 5: "INT", 8: "FLOAT", 10: "CEXOSTRING",
     11: "RESREF", 12: "LOCSTR", 14: "STRUCT", 15: "LIST"}


def field(i, ind):
    t, l, v = struct.unpack_from("<III", d, fo + i * 12)
    name = labels[l]
    if t == 15:
        n = struct.unpack_from("<I", d, lio + v)[0]
        print(ind + f"{name}: LIST[{n}]")
        for k in range(n):
            st(struct.unpack_from("<I", d, lio + v + 4 + k * 4)[0], ind + "  ")
    elif t == 14:
        print(ind + f"{name}: STRUCT")
        st(v, ind + "  ")
    elif t == 11:
        n = d[fdo + v]
        print(ind + f"{name}: RESREF {d[fdo + v + 1:fdo + v + 1 + n].decode()}")
    elif t == 10:
        n = struct.unpack_from("<I", d, fdo + v)[0]
        print(ind + f"{name}: STR {d[fdo + v + 4:fdo + v + 4 + n].decode('latin1')}")
    else:
        print(ind + f"{name}: {T.get(t, t)} {v}")


def st(i, ind=""):
    sid, off, cnt = struct.unpack_from("<III", d, so + i * 12)
    print(ind + f"<struct id={sid:#x} fields={cnt}>")
    if cnt == 1:
        field(off, ind + " ")
    else:
        for k in range(cnt):
            field(struct.unpack_from("<I", d, fio + off + k * 4)[0], ind + " ")


st(0)
