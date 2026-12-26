"""The sounds of the module for the list on the preview page: what stands in its palette of sounds, to listen to"""
import re

from nwn import erf

import hakbox
import scenes
import soundbook
import wavebox
from module_check import load_gff
from switcher import Kind, Row

MOST = 12  # files of one sound


def names_in(fields):
    return [name for one in fields.get("Sounds", ()) if (name := str(one.get("Sound") or "").lower())]


def rows(files, haks, find):
    out = []
    for name in sorted(files):
        if name.endswith(".uts"):
            fields = load_gff(files[name])[0]
            many = len(names_in(fields))
            goes = "On and on" if fields.get("Continuous") or fields.get("Looping") else "Now and then"
            out.append(Row(name, scenes.palette_name(fields) or name[:-4], f"{goes}, {many} sound{'' if many == 1 else 's'}", files[name]))
    return out


def drawn(on, code, title, **more):
    shown, fields = [], on.fields(code)
    for n, name in enumerate(names_in(fields)[:MOST], 1):
        if not (data := on.sound_file(name)):
            continue
        try:
            sound = wavebox.read(data)
        except ValueError:
            continue
        shown.append({"take": name, "name": f"{title} {n}" if len(names_in(fields)) > 1 else title, "from": "in your module", "data": data, "like": wavebox.about(sound), "wave": wavebox.shape(sound), "loop": bool(fields.get("Looping"))})
    if not shown:
        raise ValueError("none of its files is there")
    return on.listen(title, shown, **more)


FREE = re.compile(r"\| (?:public domain|cc0|pd|cc by)(?: \d(?:\.\d)?)? \|", re.I)  # and nothing else: "CC BY-NC" isn't


def clips(on, code, title):
    """Those that may leave this computer: from the internet and free, which the hak itself says, or made here or by the user, which their own list says. All others may be of the game, or made from it"""
    out, fields = [], on.fields(code)
    for name in dict.fromkeys(names_in(fields)):
        for hak in on.haks:
            try:
                path = hakbox.hak_path(hak)
                if not path.is_file() or not hakbox.ours(path) or f"{name}.wav" not in hakbox.files_of(path):
                    continue
                with path.open("rb") as file:
                    archive = erf.Reader(file)
                    data, line = archive[f"{name}.wav"], hakbox.credited(archive[hakbox.CREDITS] if hakbox.CREDITS in archive.filenames else b"").get(f"{name}.wav", "")
            except (ValueError, OSError, KeyError):
                continue
            by = ", ".join(line.split(" | ")[1:4]) if FREE.search(line) else "" if line else soundbook.origin(data)
            if by:
                out.append((f"{title} {len(out) + 1}" if len(names_in(fields)) > 1 else title, data, by))
            break  # the first hak that has it is the one that is heard
    return out[:MOST]


KIND = Kind("sound", "Sounds", "No sound of your own yet. Say to your agent: \"crows now and then by day\".", rows, drawn, drawable=False, clips=clips)
