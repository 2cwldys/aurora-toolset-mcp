"""Summarise stock door tiles. Run from a folder holding ref/<name>.set: doors_ref.py tde01 tdc01"""
import re
import sys
from collections import Counter, defaultdict

for name in sys.argv[1:]:
    t = open(f"ref/{name}.set", encoding="latin1").read()
    secs = re.split(r"\n(?=\[)", t.replace("\r", ""))
    tiles, doors = {}, defaultdict(list)
    for s in secs:
        m = re.match(r"\[TILE(\d+)\]", s)
        if m:
            tiles[int(m.group(1))] = dict(l.split("=", 1) for l in s.splitlines() if "=" in l)
        m = re.match(r"\[TILE(\d+)DOOR(\d+)\]", s)
        if m:
            doors[int(m.group(1))].append(dict(l.split("=", 1) for l in s.splitlines() if "=" in l))
    print("=====", name)
    print("crossers:", re.findall(r"\[CROSSER\d+\]\nName=(\w+)", t.replace("\r", "")))
    print("rules/secondary:", re.findall(r"\[SECONDARY RULES\]\nCount=(\d+)", t.replace("\r", "")))
    groups = set()
    for s in secs:
        if re.match(r"\[GROUP\d+\]", s):
            groups |= {int(x) for x in re.findall(r"Tile\d+=(\d+)", s)}
    rows = Counter()
    ex = {}
    for n, d in tiles.items():
        cr = [d[k] for k in ("Top", "Right", "Bottom", "Left")]
        if "Doorway" not in cr or any(c and c != "Doorway" for c in cr):
            continue
        corners = "".join(d[k][0] for k in ("TopLeft", "TopRight", "BottomRight", "BottomLeft"))
        if not set(corners) <= {"W", "F"}:
            continue
        edges = "".join("TRBL"[i] if cr[i] else "-" for i in range(4))
        hooks = []
        for h in doors.get(n, []):
            hooks.append((float(h["X"]), float(h["Y"]), float(h["Z"]), float(h["Orientation"]), h["Type"]))
        key = (corners, edges, n in groups)
        rows[key] += 1
        ex.setdefault(key, (n, d["Model"], d["PathNode"], d["Orientation"], hooks))
    for k in sorted(rows):
        print(k, rows[k], ex[k])
    # all hook positions and how many tiles have a hook per edge
    pos = Counter()
    for n, hs in doors.items():
        for h in hs:
            pos[(h["X"], h["Y"], h["Orientation"], h["Type"])] += 1
    print("hook positions:", pos.most_common(14))
