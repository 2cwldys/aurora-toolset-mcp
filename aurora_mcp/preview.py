"""Small pictures and low-quality videos of the toolset window, for the user to look at."""
import io
import re
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw

import stage

MOST_SECONDS = 300
MOST_FILES, MOST_BYTES, MOST_HOURS = 20, 50_000_000, 24  # previews beyond any of these are deleted
OURS = re.compile(r"\d{8}_\d{6}_[\w-]{1,40}\.(jpg|webp|avif)")


def small(image, width):
    if image.width <= width:
        return image
    return image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)


def file_for(folder, name, kind):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)[:40] or "preview"
    return folder / f"{time.strftime('%Y%m%d_%H%M%S')}_{safe}.{kind}"


def tidy(folder, files=MOST_FILES, size=MOST_BYTES, hours=MOST_HOURS):
    """Delete previews that are too old or over the limits. Only files that this program named itself. -> how many went"""
    total, gone = 0, 0
    if not Path(folder).is_dir():
        return 0
    ours = sorted((p for p in Path(folder).iterdir() if p.is_file() and OURS.fullmatch(p.name)), reverse=True)
    for number, path in enumerate(ours):
        total += path.stat().st_size
        if number >= files or number and total > size or time.time() - path.stat().st_mtime > hours * 3600:
            try:
                path.unlink()
                gone += 1
            except OSError:
                pass  # open in a viewer: next time
    if gone and not any(Path(folder).iterdir()):
        Path(folder).rmdir()
    return gone


class Frame:
    """One video picture, kept compressed until the encoder asks for it, so that long videos don't fill the memory."""
    mode = "RGB"

    def __init__(self, image):
        self.size, out = image.size, io.BytesIO()
        image.save(out, "JPEG", quality=92, subsampling=0)
        self.data = out.getvalue()

    def image(self):
        return Image.open(io.BytesIO(self.data)).convert("RGB")

    def seek(self, number):
        if number:
            raise EOFError

    def tobytes(self, *_):
        return self.image().tobytes()


def picture(image, folder, name, width=1024):
    path = file_for(folder, name, "jpg")
    small(image, width).convert("RGB").save(path, "JPEG", quality=60, optimize=True)
    tidy(folder)
    return path


def kept(image, folder, title):
    """A picture that stays, as good as it was drawn, such as the map of an area. The next one of the same title takes its place -> its path"""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{' '.join(re.sub(r'[^\w -]+', ' ', title).split()) or 'picture'}.jpg"
    stage.saved(image, path, "JPEG", quality=92)
    return path


class Recorder:
    """Takes a few pictures a second in the background and joins them into one animated AVIF, which browsers play. It is about half as big
    as WebP and keeps text readable."""
    def __init__(self, grab, width=1024, rate=4):
        self.grab, self.width, self.gap = grab, width, 1 / rate
        self.last, self.frames, self.done, self.error = None, [], threading.Event(), None
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        began = time.time()
        while not self.done.is_set() and time.time() - began < MOST_SECONDS:
            start = time.time()
            try:
                image, pointer = self.grab()
                scale = min(1, self.width / image.width)
                image = small(image, self.width).convert("RGB")
                if pointer:
                    x, y = pointer[0] * scale, pointer[1] * scale
                    ImageDraw.Draw(image).polygon([(x, y), (x, y + 13), (x + 4, y + 10), (x + 10, y + 9)],
                                                  fill=(0, 170, 255), outline=(255, 255, 255))
                seen = image.tobytes()
                if seen != self.last:  # nothing changed: the last frame just stays longer
                    if self.frames and self.frames[0][0].size != image.size:
                        image = image.resize(self.frames[0][0].size)
                    self.frames.append((Frame(image), start - began))
                    self.last = seen
            except Exception as err:
                self.error = err  # a window closing mid-picture; the next one usually works
            self.done.wait(max(0.02, self.gap - (time.time() - start)))
        self.length = time.time() - began

    def finish(self, folder, name):
        self.done.set()
        self.thread.join(10)
        if not self.frames:
            raise RuntimeError(f"Nothing was recorded: {self.error}")
        ends = [at for _, at in self.frames[1:]] + [self.length]
        times = [max(60, round((end - at) * 1000)) for (_, at), end in zip(self.frames, ends)]
        path = file_for(folder, name, "avif")
        first, *rest = [frame for frame, _ in self.frames]
        first.image().save(path, "AVIF", save_all=True, append_images=rest, duration=times, quality=35, speed=8,
                           max_threads=2)
        tidy(folder)
        return path, self.length
