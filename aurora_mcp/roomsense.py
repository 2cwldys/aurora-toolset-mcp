"""The rooms of an area as it is: open ground that hangs together, and ready-made ones. How somebody plans new ones is the matter of a library, see shelf.Planner. Engine."""
import json
from pathlib import Path

from land import AROUND, SIDES

SOLID = ("wall", "rock", "black", "trees", "building", "cliff", "mountain")  # grounds nobody walks on, the first one a tileset has
ALSO = {"chasm": ("chasm", "chasym", "pit"), "pit": ("pit", "chasm", "chasym"), "water": ("water",), "lava": ("lava",)}
# nine of ten doorways in the game's own areas have a door. Which one they mostly have, by tileset, and what behind it asks for another one
DOORS = {"tdc01": "nw_door_stone", "tde01": "nw_door_evlstone", "tds01": "nw_door_metal", "tid01": "nw_door_jeweled", "tdr01": "nw_door_rusted", "ttu01": "nw_door_stone"}


class Known(dict):
    """{area: {number of a room: its tiles}} as they were told, kept in a small file, so that room 2 of an area is room 2 tomorrow, too. module: whose areas they are"""
    def __init__(self, path, module):
        self.path, self.module = Path(path), str(module).lower()
        super().__init__({area: {int(n): {tuple(tile) for tile in tiles} for n, tiles in every.items()} for area, every in self.all().get(self.module, {}).items()})

    def all(self):
        try:
            return json.loads(self.path.read_text("utf-8"))
        except (OSError, ValueError):
            return {}

    def __setitem__(self, area, every):
        super().__setitem__(area, every)
        others = [one for one in self.all().items() if one[0] != self.module][-29:]  # those of the last 30 modules
        mine = {area: {n: sorted(map(list, tiles)) for n, tiles in every.items()} for area, every in self.items()}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(dict(others) | {self.module: mine}), "utf-8")


def found(land):
    """The rooms of an area as it is: {number: its tiles}, open ground that hangs together, and ready-made rooms with a door. Wide caverns are cut into parts of about 4 x 4 tiles"""
    solid = {n for n in {name for name, _ in land.corner.values()} if n in SOLID or land.set.called.get(n, n).lower() in SOLID} | {n for names in ALSO.values() for n in names}
    left, out = {spot for spot, (name, _) in land.corner.items() if name not in solid}, []
    while left:
        todo, those = [min(left)], set()
        while todo:
            spot = todo.pop()
            if spot in left:
                left.discard(spot)
                those.add(spot)
                todo += [(spot[0] + dx, spot[1] + dy) for dx, dy in SIDES]
        tiles = {(x - dx, y - dy) for x, y in those for dx, dy in AROUND if land.inside(x - dx, y - dy)}
        parts = {}
        for x, y in tiles:
            parts.setdefault((x // 4, y // 4) if len(tiles) > 30 else 0, set()).add((x, y))
        out += [parts[key] for key in sorted(parts)]
    taken, ready = set().union(*out) if out else set(), {}
    for tile, name in land.fixed.items():
        if tile not in taken:
            ready.setdefault(name, set()).add(tile)
    for name in sorted(ready):  # tiles of the same name that touch are one
        rest = set(ready[name])
        while rest:
            todo, those = [min(rest)], set()
            while todo:
                tile = todo.pop()
                if tile in rest:
                    rest.discard(tile)
                    those.add(tile)
                    todo += [(tile[0] + dx, tile[1] + dy) for dx, dy in SIDES]
            out.append(those)
    return dict(enumerate(sorted(out, key=lambda t: (min(y for _, y in t), min(x for x, _ in t))), 1))
