"""Minimal NWN KEY/BIF reader.

    python tools/research/keybif.py list "tde01*"
    python tools/research/keybif.py get "tde01.set" <folder outside the repo>
"""
import fnmatch
import os
import struct
import sys

NWN = os.environ.get("NWN_INSTALL_DIR", r"C:\Games\Steam\steamapps\common\Neverwinter Nights")
TYPES = {3: "tga", 2002: "mdl", 2013: "set", 2016: "wok", 2017: "2da", 2022: "txi",
         2030: "itp", 2033: "dds", 2036: "ltr", 2037: "gff", 2052: "dwk", 2053: "pwk"}
TYPES.update({2052: "dwk", 2053: "pwk", 2016: "wok"})


def load_key(path):
    d = open(path, "rb").read()
    sig, ver, nbif, nkey, off_f, off_k = struct.unpack_from("<4s4sIIII", d, 0)
    assert sig == b"KEY ", sig
    bifs = []
    for i in range(nbif):
        size, noff, nlen, drives = struct.unpack_from("<IIHH", d, off_f + i * 12)
        bifs.append(d[noff:noff + nlen].rstrip(b"\0").decode().replace("\\", "/"))
    res = []
    for i in range(nkey):
        o = off_k + i * 22
        ref = d[o:o + 16].rstrip(b"\0").decode("latin1").lower()
        rtype, rid = struct.unpack_from("<HI", d, o + 16)
        res.append((ref, rtype, rid >> 20, rid & 0xFFFFF))
    return bifs, res


def read_res(bifpath, idx):
    with open(bifpath, "rb") as f:
        h = f.read(20)
        sig, nvar, nfix, off = struct.unpack("<8sIII", h)
        f.seek(off + idx * 16)
        rid, o, size, t = struct.unpack("<IIII", f.read(16))
        f.seek(o)
        return f.read(size)


def main():
    cmd = sys.argv[1]
    bifs, res = load_key(os.path.join(NWN, "data", "nwn_base.key"))
    if cmd == "list":
        pat = sys.argv[2]
        for ref, t, b, i in res:
            name = f"{ref}.{TYPES.get(t, t)}"
            if fnmatch.fnmatch(name, pat):
                print(name, bifs[b])
    elif cmd == "get":
        pat, out = sys.argv[2], sys.argv[3]
        os.makedirs(out, exist_ok=True)
        n = 0
        for ref, t, b, i in res:
            name = f"{ref}.{TYPES.get(t, t)}"
            if fnmatch.fnmatch(name, pat):
                p = os.path.join(NWN, bifs[b].replace("/", os.sep))
                if not os.path.exists(p):
                    p = os.path.join(NWN, "data", os.path.basename(bifs[b]))
                open(os.path.join(out, name), "wb").write(read_res(p, i))
                n += 1
        print("extracted", n)


main()
