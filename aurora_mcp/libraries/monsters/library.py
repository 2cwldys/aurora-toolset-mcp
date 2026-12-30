"""New monsters: what this library brings along. monsters.py puts a new body, other colors and movements on the bones of a creature of the game"""
import functools
from typing import Any

import farmyard
import hakbox
import modelbox
import monsters
import nearest
from shelf import Library, bench

here = Library(__file__, "1.0", "a new monster, animal or person with a body, colors, movements or sounds of its own, on the bones of one of the game",
               needs=("things",),
               words=r"\b(?:(?:new|custom|own) (?:monster|creature|animal|beast)s?|monster that)\b",
               tries=[("a dark cave with a monster of its own: a wolf with green scales that is twice as large as others", {
                       "the wolf": lambda old, new: bool(new.who(".*wolf")),
                       "inside": lambda old, new: any(map(new.inside, new.areas))})])


@here.tool(sees=lambda **values: bench.seen_in_hak(make_monster, **values), in_hak=True, whole=True)
def make_monster(hak: str, code: str, name: str, moves_like: str = "", model: str | None = None, size: float = 1.0, description: str | None = None,
                 textures: dict[str, str] | None = None, movements: dict[str, dict[str, Any]] | None = None, movements_file: str | None = None,
                 sounds: dict[str, str | list[str]] | None = None, cells: dict[str, str | int | float | None] | None = None, repair: bool = True):
    """A new monster, animal or person with a body, movements or sounds of its own, in a hak of your own; read guide('new_monsters') first
    (colors of skin, hair and clothes: edit_blueprint). moves_like: the creature of the game whose bones, movements and abilities it gets, such as "Troll". model: a
    .glb modeled around model_for_blender of that creature; without it it keeps that body, and textures {"all": "#5a9ad0"} repaint it. size 0.5: half as large. It
    comes into the open module by itself; then place(kind creature, what = name).

    model: in the same pose as that creature. textures: single ones, too: {"c_troll": "ice.png"}. It gets a row in appearance.2da, a portrait and a blueprint. The model needs no rigging: an object named after a bone moves only with that one, all others
    bend like skin.
    movements: that creature's own, changed: {"idle": {"seconds": 4, "bones": {"torso_g": [[0,0,0,0], [2,20,0,0], [4,0,0,0]]}}}: rows of time, degrees of
    nodding forward, leaning right, turning left. Or keyframed in Blender on the empties bone_...: movements_file, or in model.
    sounds: {"attack": ["growl", "roar.wav"], "death": "moan", "like": "Wolf"}: files (.wav, .mp3), voices made here (growl, roar, grunt, screech, hiss, moan,
    squeal, rumble, chitter), or another creature's.
    Without moves_like it is the creature that comes nearest to its name.
    Sheep, goats, pigs, cats, pigeons, camels, scorpions, frogs and octopuses are ready, with bodies and movements of their own: name="Black Sheep", "Ram", "Lamb", "White Dove", "Pack Camel", without model and moves_like.
    cells: other columns of appearance.2da. It is checked to be compatible with the creature it moves like. Faults of the model are repaired, and the answer
    says which; repair=false leaves them."""
    tables, was = functools.partial(bench.table_for, hak), modelbox.made_before(hak, code, bench.own_files(), "utc")
    face = hakbox.all_files(hak, like=rf"po_{code.lower()}_h\.tga$").get(f"po_{code.lower()}_h.tga", b"")
    if (ours := farmyard.kind_of(name) or farmyard.kind_of(code)) and not (model or moves_like or textures or movements or movements_file):
        files, said, parts, face, film = farmyard.made(code, name, ours, f"{description or ''}. {name}", size, description, cells, tables, sounds, was, face)
    else:
        files, said, parts, face, film = monsters.monster(code, name, model, moves_like, size, description, cells, tables, None, textures, movements, sounds, movements_file, repair, was, face)
    mine = {file: files.pop(file) for file in [*files] if file.endswith(".utc")}  # a blueprint in a hak can't be opened in the toolset, nor changed with edit_blueprint
    return bench.into_hak(hak, files, said, parts, face, mine) + ([bench.picture(film)] if film else [])


nearest.BRINGS.append(farmyard.wanted)
