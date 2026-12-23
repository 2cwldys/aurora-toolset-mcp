"""Small pictures and low-quality videos of the toolset window, for the user to look at."""
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw

MOST_SECONDS = 300


def small(image, width):
    if image.width <= width:
        return image
    return image.resize((width, round(image.height * width / image.width)), Image.BILINEAR)


def file_for(folder, name, kind):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)[:40] or "preview"
    return folder / f"{time.strftime('%Y%m%d_%H%M%S')}_{safe}.{kind}"


def picture(image, folder, name, width=960):
    path = file_for(folder, name, "jpg")
    small(image, width).convert("RGB").save(path, "JPEG", quality=55, optimize=True)
    return path


class Recorder:
    """Takes a few pictures a second in the background and joins them into one animated WebP, which browsers play."""
    def __init__(self, grab, width=800, rate=4):
        self.grab, self.width, self.gap = grab, width, 1 / rate
        self.frames, self.done, self.error = [], threading.Event(), None
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        began = time.time()
        while not self.done.is_set() and time.time() - began < MOST_SECONDS:
            start = time.time()
            try:
                image, pointer = self.grab()
                scale = min(1, self.width / image.width)
                image = small(image, self.width)
                if pointer:
                    x, y = pointer[0] * scale, pointer[1] * scale
                    ImageDraw.Draw(image).polygon([(x, y), (x, y + 13), (x + 4, y + 10), (x + 10, y + 9)],
                                                  fill=(0, 170, 255), outline=(255, 255, 255))
                if self.frames and self.frames[-1][0].size == image.size \
                        and self.frames[-1][0].tobytes() == image.tobytes():
                    self.frames[-1][1] = start - began  # nothing changed: hold the last frame longer
                else:
                    self.frames.append([image, start - began])
            except Exception as err:
                self.error = err  # a window closing mid-picture; the next one usually works
            self.done.wait(max(0.02, self.gap - (time.time() - start)))
        self.length = time.time() - began

    def finish(self, folder, name):
        self.done.set()
        self.thread.join(10)
        if not self.frames:
            raise RuntimeError(f"Nothing was recorded: {self.error}")
        size = (max(f.width for f, _ in self.frames), max(f.height for f, _ in self.frames))
        pages, times = [], []
        for index, (frame, at) in enumerate(self.frames):
            page = Image.new("RGB", size)
            page.paste(frame)
            pages.append(page)
            until = self.frames[index + 1][1] if index + 1 < len(self.frames) else self.length
            times.append(max(60, round((until - at) * 1000)))
        path = file_for(folder, name, "webp")
        pages[0].save(path, "WEBP", save_all=True, append_images=pages[1:], duration=times, loop=0, quality=35, method=2)
        return path, self.length
