"""The sounds of the module for the list on the preview page: what stands in its palette of sounds, to listen to"""
import scenes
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


KIND = Kind("sound", "Sounds", "No sound of your own yet. Say to your agent: \"crows now and then by day\".", rows, drawn, drawable=False)
