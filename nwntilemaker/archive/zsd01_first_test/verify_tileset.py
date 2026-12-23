"""Check the finished zsd01.hak: archive integrity, .set references, walkmesh and mesh rules.

Run after pack_hak.py:
    python verify_tileset.py <output_dir>
"""
import math
import os
import re
import struct
import sys

out = os.path.abspath(sys.argv[1])
TYPES = {3: "tga", 2002: "mdl", 2013: "set", 2016: "wok", 2030: "itp"}
failures = []


def check(ok, message):
    print(("ok   " if ok else "FAIL ") + message)
    if not ok:
        failures.append(message)


def read_hak(path):
    d = open(path, "rb").read()
    sig, ver, _, _, count, _, keys, table = struct.unpack_from("<4s4sIIIIII", d, 0)
    assert (sig, ver) == (b"HAK ", b"V1.0")
    res = {}
    for i in range(count):
        name = d[keys + i * 24:keys + i * 24 + 16].rstrip(b"\0").decode()
        rid, rtype = struct.unpack_from("<IH", d, keys + i * 24 + 16)
        off, size = struct.unpack_from("<II", d, table + rid * 8)
        res[f"{name}.{TYPES[rtype]}"] = d[off:off + size]
    return res


def parse_wok(text):
    lines = text.splitlines()
    i = next(n for n, l in enumerate(lines) if l.strip().startswith("verts"))
    nv = int(lines[i].split()[1])
    verts = [tuple(map(float, l.split())) for l in lines[i + 1:i + 1 + nv]]
    j = next(n for n, l in enumerate(lines) if l.strip().startswith("faces"))
    nf = int(lines[j].split()[1])
    faces = []
    for l in lines[j + 1:j + 1 + nf]:
        p = l.split()
        faces.append((int(p[0]), int(p[1]), int(p[2]), int(p[7])))
    return verts, faces


def normal(a, b, c):
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


def rotate(p, turns):
    x, y, z = p
    for _ in range(turns):
        x, y = -y, x
    return (round(x, 3), round(y, 3), round(z, 3))


hak = read_hak(os.path.join(out, "zsd01.hak"))
print(len(hak), "resources in hak")

# .set
raw = hak["zsd01.set"]
check(b"\r\n" in raw and b"\n" not in raw.replace(b"\r\n", b""), ".set uses CRLF only")
text = raw.decode("ascii")
sections = re.split(r"\r\n(?=\[)", text)
tiles = {}
for s in sections:
    m = re.match(r"\[TILE(\d+)\]", s)
    if m:
        tiles[int(m.group(1))] = dict(l.split("=", 1) for l in s.splitlines() if "=" in l)
count = int(re.search(r"\[TILES\]\r\nCount=(\d+)", text).group(1))
check(count == len(tiles) == 6, f".set tile count {count} matches {len(tiles)} tile sections")

patterns = {}
for n, t in tiles.items():
    model = t["Model"]
    check(f"{model}.mdl" in hak and f"{model}.wok" in hak, f"{model} has mdl and wok")
    check(len(model) <= 16, f"{model} fits 16 characters")
    check(f"{t['ImageMap2D']}.tga" in hak, f"{t['ImageMap2D']} minimap present")
    patterns[n] = "".join(t[k][0] for k in ("TopLeft", "TopRight", "BottomRight", "BottomLeft"))

# every corner combination must be reachable by rotating some tile
missing = []
for i in range(16):
    target = "".join("WF"[(i >> b) & 1] for b in range(4))
    if not any(target == p[k:] + p[:k] for p in patterns.values() for k in range(4)):
        missing.append(target)
check(not missing, f"all 16 corner combinations covered (missing: {missing})")

# textures referenced by models
for name, data in hak.items():
    if name.endswith(".mdl"):
        body = data.decode("ascii")
        for tex in set(re.findall(r"bitmap (\S+)", body)):
            check(f"{tex}.tga" in hak, f"{name} texture {tex} present")
        check("renderhint" not in body, f"{name} has no renderhint")
        check(re.search(r"node aabb", body) is not None, f"{name} contains aabb node")
        check(all(s in body for s in ("ml1", "ml2", "sl1", "sl2")), f"{name} has ml/sl nodes")
        check(max(len(n) for n in re.findall(r"^node \w+ (\S+)", body, re.M)) <= 32, f"{name} node names fit 32")

# walkmesh rules
edges = {}
for n, t in tiles.items():
    model = t["Model"]
    verts, faces = parse_wok(hak[f"{model}.wok"].decode("ascii"))
    area = 0.0
    bad_normals = 0
    degenerate = 0
    for a, b, c, mat in faces:
        nn = normal(verts[a], verts[b], verts[c])
        length = math.sqrt(sum(v * v for v in nn))
        if length < 1e-6:
            degenerate += 1
        if abs(nn[2]) > 1e-6:
            area += abs(nn[2]) / 2
            if nn[2] < 0:
                bad_normals += 1
        if mat == 4 and verts[a][2] != 0:
            bad_normals += 1
    check(abs(area - 100) < 1e-3, f"{model} walkmesh covers 100 sq m (got {area:.2f})")
    check(bad_normals == 0 and degenerate == 0, f"{model} walkmesh faces valid")
    floor_area = sum(abs(normal(verts[a], verts[b], verts[c])[2]) / 2 for a, b, c, m in faces if m == 4)
    print(f"     {model}: {patterns[n]} walkable {floor_area:.2f} sq m")
    border = [v for v in verts if abs(abs(v[0]) - 5) < 1e-6 or abs(abs(v[1]) - 5) < 1e-6]
    for turns in range(4):
        rot = [rotate(v, turns) for v in border]
        for side, test in (("top", lambda p: p[1] == 5), ("right", lambda p: p[0] == 5),
                           ("bottom", lambda p: p[1] == -5), ("left", lambda p: p[0] == -5)):
            axis = 0 if side in ("top", "bottom") else 1
            profile = tuple(sorted({(p[axis], p[2]) for p in rot if test(p)}))
            edges[(n, turns, side)] = profile

# rotate() turns counter-clockwise: new corners are the old list shifted left
def corners_at(pattern, turns):
    return pattern[turns:] + pattern[:turns]


mismatch = 0
pairs = 0
for (n1, t1, s1), p1 in edges.items():
    if s1 == "right":
        c1 = corners_at(patterns[n1], t1)
        for (n2, t2, s2), p2 in edges.items():
            if s2 == "left":
                c2 = corners_at(patterns[n2], t2)
                if c1[1] == c2[0] and c1[2] == c2[3]:   # TR=TL and BR=BL
                    pairs += 1
                    mismatch += p1 != p2
    if s1 == "top":
        c1 = corners_at(patterns[n1], t1)
        for (n2, t2, s2), p2 in edges.items():
            if s2 == "bottom":
                c2 = corners_at(patterns[n2], t2)
                if c1[0] == c2[3] and c1[1] == c2[2]:   # TL=BL and TR=BR
                    pairs += 1
                    mismatch += p1 != p2
check(pairs > 0 and mismatch == 0, f"walkmesh edges match for all {pairs} legal neighbour pairs")

# visible meshes: every upright wall face must look towards walkable floor
for n, t in tiles.items():
    body = hak[f"{t['Model']}.mdl"].decode("ascii")
    bad = 0
    for block in re.findall(r"node trimesh (\S+_(?:wall_lo|wall_hi))\n(.*?)endnode", body.replace("\r", ""), re.S):
        lines = block[1].splitlines()
        i = next(k for k, l in enumerate(lines) if l.strip().startswith("verts"))
        verts = [tuple(map(float, l.split())) for l in lines[i + 1:i + 1 + int(lines[i].split()[1])]]
        j = next(k for k, l in enumerate(lines) if l.strip().startswith("faces"))
        for l in lines[j + 1:j + 1 + int(lines[j].split()[1])]:
            a, b, c = map(int, l.split()[:3])
            nn = normal(verts[a], verts[b], verts[c])
            mid = [(verts[a][k] + verts[b][k] + verts[c][k]) / 3 for k in range(2)]
            length = math.hypot(nn[0], nn[1])
            probe = (mid[0] + nn[0] / length * 0.5, mid[1] + nn[1] / length * 0.5)
            wv, wf = parse_wok(hak[f"{t['Model']}.wok"].decode("ascii"))
            over_floor = False
            for fa, fb, fc, m in wf:
                if m != 4:
                    continue
                p = [wv[fa], wv[fb], wv[fc]]
                s = [(p[(q + 1) % 3][0] - p[q][0]) * (probe[1] - p[q][1])
                     - (p[(q + 1) % 3][1] - p[q][1]) * (probe[0] - p[q][0]) for q in range(3)]
                if all(v >= -1e-9 for v in s) or all(v <= 1e-9 for v in s):
                    over_floor = True
            bad += not over_floor
    check(bad == 0, f"{t['Model']} wall faces all point at the floor")

print()
print("ALL CHECKS PASSED" if not failures else f"{len(failures)} CHECK(S) FAILED")
sys.exit(1 if failures else 0)
