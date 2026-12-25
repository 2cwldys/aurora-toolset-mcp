"""Makes textures larger with a model that was trained on game textures, and keeps them what they are: colors, seams, see-through parts.

    ..\\runtime\\python.exe upscale.py PICTURE_OR_FOLDER... [--out FOLDER] [--times 4] [--most 2048]
    ..\\runtime\\python.exe upscale.py --job JOB.json          for the agent
On Linux: linux/bin/python upscale.py ... after setup.sh
"""
import ctypes
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if sys.platform == "win32":  # on Linux setup.sh made a Python with packages of its own
    sys.path.insert(0, str(HERE / "packages"))

import numpy as np
from PIL import Image, ImageFilter

INSIDE, EDGE = 256, 16  # of one piece: always the same size, since the graphics card prepares itself for each size anew
RUNS_ON = {"Dml": "the graphics card", "CUDA": "the graphics card", "MIGraphX": "the graphics card", "ROCM": "the graphics card", "CPU": "the processor (slow)"}  # the first that works
FAR = 7.0               # how far a picture may move away from its original before it is mixed with a plain enlargement


def somebody_plays():
    """Whether a program fills the screen, as a game does"""
    state = ctypes.c_int()
    try:
        ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
    except (AttributeError, OSError):  # not on Windows
        return False
    return state.value in (2, 3)


class Upscaler:
    share = 1.0  # of the graphics card's time

    def __init__(self, model=HERE / "model" / "4xTextureDAT2_otf.onnx"):
        import onnxruntime
        quiet = onnxruntime.SessionOptions()
        quiet.log_severity_level = 3
        there = onnxruntime.get_available_providers()
        if "CUDAExecutionProvider" in there and hasattr(onnxruntime, "preload_dlls"):
            onnxruntime.preload_dlls()  # those that setup.sh put beside it
        for one in [p for p in RUNS_ON if f"{p}ExecutionProvider" in there]:
            try:
                self.session = onnxruntime.InferenceSession(str(model), quiet, providers=[f"{one}ExecutionProvider"])
                if self.session.get_providers()[0] != f"{one}ExecutionProvider":  # it went to the processor by itself
                    raise RuntimeError(f"{one} doesn't work here")
                self.into = self.session.get_inputs()[0].name
                self.piece(np.zeros((INSIDE + 2 * EDGE, INSIDE + 2 * EDGE, 3), np.uint8))
                self.runs_on = one
                return
            except Exception as error:
                last = error
        raise RuntimeError(f"The model doesn't run here: {last}")

    def piece(self, rgb):
        begun = time.perf_counter()
        out = self.session.run(None, {self.into: rgb.astype(np.float32).transpose(2, 0, 1)[None] / 255})[0][0]
        if self.share < 1:
            time.sleep(min(5, (time.perf_counter() - begun) * (1 / self.share - 1)))
        return np.clip(out.transpose(1, 2, 0), 0, 1) * 255

    def enlarged(self, rgb):
        """Four times as large. A picture that goes on at its other side is continued there, so that no seam comes in"""
        high, wide = rgb.shape[:2]
        fill = lambda n: -n % INSIDE
        around = rgb
        for axis, size in ((0, high), (1, wide)):
            pad = [(0, 0)] * 3
            pad[axis] = EDGE, EDGE + fill(size)
            around = np.pad(around, pad, "wrap" if goes_on(rgb, axis) else "symmetric" if size > EDGE + fill(size) else "edge")
        out = np.zeros((high * 4, wide * 4, 3), np.float32)
        for y in range(0, high, INSIDE):
            for x in range(0, wide, INSIDE):
                made = self.piece(around[y:y + INSIDE + 2 * EDGE, x:x + INSIDE + 2 * EDGE])[EDGE * 4:-EDGE * 4, EDGE * 4:-EDGE * 4]
                part = out[y * 4:(y + INSIDE) * 4, x * 4:(x + INSIDE) * 4]
                part[:] = made[:part.shape[0], :part.shape[1]]
        return out


def goes_on(rgb, axis):
    """Whether its last line continues in its first one, as in a wall that repeats"""
    lines = np.moveaxis(rgb.astype(np.float32), axis, 0)
    return len(lines) > 8 and np.abs(lines[0] - lines[-1]).mean() <= 1.6 * np.abs(np.diff(lines, axis=0)).mean() + 0.5


def sized(array, size, how):
    """Each channel for itself, without rounding"""
    return np.stack([np.asarray(Image.fromarray(array[..., n].astype(np.float32), "F").resize(size, how)) for n in range(array.shape[2])], 2)


def soft(array, far=1.5):
    """Blurred, over the edges as if the picture repeated"""
    steps = np.arange(-4, 5)
    weights = np.exp(-steps ** 2 / (2 * far * far))
    for axis in (0, 1):
        array = sum(np.roll(array, n, axis) * w for n, w in zip(steps, weights / weights.sum()))
    return array


def bleeding(rgb, alpha, rounds=8):
    """What can't be seen takes the color of what is beside it, or its color would shine through at the edge"""
    out, solid = rgb.astype(np.float32), alpha > 8
    for _ in range(rounds):
        if solid.all() or not solid.any():
            break
        total, many = np.zeros_like(out), np.zeros(solid.shape, np.float32)
        for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            near = np.roll(solid, step, axis)
            total += np.roll(out, step, (axis,)) * near[..., None]
            many += near
        take = ~solid & (many > 0)
        out[take] = total[take] / many[take][:, None]
        solid = solid | take
    return out


def matched(new, old):
    """The new picture with the tones of the old one: every small area is as light and as colored as before"""
    size = old.shape[1], old.shape[0]
    off = soft(old.astype(np.float32)) - soft(sized(new, size, Image.Resampling.BOX))
    return np.clip(new + sized(off, (new.shape[1], new.shape[0]), Image.Resampling.BICUBIC), 0, 255)


def drift(new, old):
    return float(np.abs(sized(new, (old.shape[1], old.shape[0]), Image.Resampling.BOX) - old).mean())


def upscaled(machine, picture, times=4, most=2048):
    """-> (the new picture, how far it is from the old one, its share of the model)"""
    picture = picture.convert("RGBA")
    pixels = np.asarray(picture)
    old, alpha = pixels[..., :3], pixels[..., 3]
    see_through = bool((alpha < 255).any())
    source = np.clip(bleeding(old, alpha), 0, 255).astype(np.uint8) if see_through else old
    new, share = matched(machine.enlarged(source), source), 1.0
    if (away := drift(new, source)) > FAR:  # it invents too much here: fine weaves, noise
        plain = np.clip(sized(source, (new.shape[1], new.shape[0]), Image.Resampling.LANCZOS), 0, 255)
        share = max(0.25, FAR / away)
        new = new * share + plain * (1 - share)
        away = drift(new, source)
    times = min(times, 4, max(1, most // max(picture.size)))
    size = picture.width * times, picture.height * times
    if times < 4:
        new = np.clip(sized(new, size, Image.Resampling.LANCZOS), 0, 255)
    out = Image.fromarray(np.round(new).astype(np.uint8), "RGB").convert("RGBA")
    if see_through:
        mask = Image.fromarray(alpha, "L").resize(size, Image.Resampling.BICUBIC)
        if np.isin(alpha, (0, 255)).all():  # leaves, bars: there or not there
            mask = mask.filter(ImageFilter.GaussianBlur(0.6)).point(lambda v: 255 if v >= 128 else 0)
        out.putalpha(mask)
    return out, away, share


def run_job(path):
    """{"seconds": 60, "times": 4, "most": 2048, "pictures": [[from, to], ...]}: a line of JSON for each finished one. Stops when the time is over."""
    job, begun = json.loads(Path(path).read_text("utf-8")), time.time()
    machine = Upscaler()
    print(json.dumps({"runs_on": machine.runs_on}), flush=True)
    for number, (source, target) in enumerate(job["pictures"]):
        if number and time.time() - begun > job.get("seconds", 60):
            break
        machine.share = 0.5 if somebody_plays() else 1.0
        with Image.open(source) as picture:
            new, away, share = upscaled(machine, picture, job.get("times", 4), job.get("most", 2048))
        partial = Path(target).with_suffix(".partial")
        new.save(partial, "PNG", compress_level=1)
        partial.replace(target)
        print(json.dumps({"done": target, "size": new.size, "drift": round(away, 2), "share": round(share, 2)}), flush=True)


def main(words):
    if "--job" in words:
        return run_job(words[words.index("--job") + 1])
    options = {"--out": None, "--times": "4", "--most": "2048"}
    for name in options:
        if name in words:
            at = words.index(name)
            options[name] = words[at + 1]
            del words[at:at + 2]
    files = [f for w in words for f in ([Path(w)] if Path(w).is_file() else sorted(p for p in Path(w).glob("*") if p.suffix.lower() in (".png", ".tga", ".jpg", ".bmp")))]
    if not files:
        raise SystemExit(__doc__)
    machine = Upscaler()
    print("Runs on", RUNS_ON[machine.runs_on])
    for file in files:
        with Image.open(file) as picture:
            was = picture.size
            new, away, _ = upscaled(machine, picture, int(options["--times"]), int(options["--most"]))
        folder = Path(options["--out"]) if options["--out"] else file.parent / "larger"
        folder.mkdir(parents=True, exist_ok=True)
        new.save(folder / f"{file.stem}.png")
        print(f"{file.name}: {was[0]} x {was[1]} -> {new.width} x {new.height}, {away:.1f} away from the original")


if __name__ == "__main__":
    main(sys.argv[1:])
