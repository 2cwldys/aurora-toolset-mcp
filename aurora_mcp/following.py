"""The open preview page follows the building: whenever something was saved, it shows the area where that was, as it is now, and marks what is new there. This goes on in a thread of
its own, so that no tool waits for it. If more is saved meanwhile, only the newest state is drawn."""
import threading
import time
from pathlib import Path

import changes
import plans
import scenes
from module_check import load_gff

PAUSE = 1.2  # seconds between two pictures, so that a page has time to show one
LATEST = 3  # seconds for which it lets a tool go first that is at work
KEPT = 3  # scenes of an area that stay: a page may still be loading one of them


def rooms_of(plan, area):
    """[[number, what it is, its tiles]] of an area inside, so that a tag there knows its room"""
    return [[n, kind, sorted(map(list, tiles))] for n, (tiles, kind) in plan.rooms_in(area).items()]


def areas_in(files):
    """{area: the bytes of its .are and .git}"""
    return {name[:-4]: (data, files.get(f"{name[:-4]}.git", b"")) for name, data in files.items() if name.endswith(".are")}


def lets_go_first(at_work, over=lambda: False):
    """Waits until no tool has been at work for a moment: of ten steps in a row only the last state is drawn. After LATEST seconds it goes on in any case, for who looks wants to see something. over: something else is wanted"""
    begun, seen = time.monotonic(), None
    while (now := time.monotonic()) - begun < LATEST and not over():
        if at_work():
            seen = now
        elif seen is None or now - seen > 0.1:
            return
        time.sleep(0.02)


class Follower:
    """page: a browser.Browser"""
    def __init__(self, page):
        self.page, self.turn = page, threading.Condition()
        self.wanted, self.thread, self.stamp, self.trouble = None, None, None, ""
        self.busy, self.then = False, lambda module, files, haks, scene: None  # then: is told what was saved, and the scene of it, if there is one
        self.known = {}  # module: what areas_in said when it was looked at last
        self.at_work = lambda: False  # whether a tool is at work. It would have only half of the time then, for in one program only one thread computes at once
        self.written = {}  # (module, area): the scenes made for it, the newest last

    def after(self, driver, area="", haks=lambda: ()):
        """After a step. driver: the session, area: where the step was, if it said so, haks: gives those of the module. Costs nothing if there was no preview or nothing was saved"""
        if not self.page.runs or not driver or not driver.module.exists() or (stamp := (str(driver.module), driver.stamp())) == self.stamp:
            return
        files, self.stamp = driver.check.files(), stamp  # read here and not in the thread: the toolset must never find its file in use
        if not self.page.is_open:  # nobody looks yet. What comes after this is new
            self.known[stamp[0]] = areas_in(files)
            return
        with self.turn:
            before = self.wanted
            if before and before[0] not in self.known:  # nobody has looked at this module yet, and its first state is not drawn any more: what came after that is new all the same
                self.known[before[0]] = areas_in(before[1])
            self.wanted = str(driver.module), files, tuple(haks()), area or (before[3] if before and before[0] == str(driver.module) else "")
            self.turn.notify()
        if not self.thread or not self.thread.is_alive():
            self.thread = threading.Thread(target=self.work, daemon=True)
            self.thread.start()

    def work(self):
        while True:
            with self.turn:
                while not self.wanted:
                    self.turn.wait()
            lets_go_first(self.at_work)
            with self.turn:
                job, self.wanted, self.busy = self.wanted, None, True
            try:
                scene = self.show(*job)
                self.then(*job[:3], scene)
                self.trouble, self.busy = "", False
                if scene:
                    time.sleep(PAUSE)
            except Exception as err:  # nothing that is built depends on this picture
                self.trouble = f"{type(err).__name__}: {err}"
                self.page.says(f"The newest state can't be shown: {str(err)[:160]}")
            finally:
                self.busy = False

    def show(self, module, files, haks, area=""):
        """-> the id of the new scene, or "" if there is nothing to show"""
        now, before = areas_in(files), self.known.get(module)
        self.known[module] = now
        if before is None:  # the first look: from now on it is known what is new
            return ""
        other = [name for name, state in now.items() if before.get(name) != state]
        if not other:
            return ""
        plan = plans.Plan(files, haks)
        named = [name for name in other if area.lower().removesuffix(".are") in (name, plan.shown(name).lower())]
        name = next(iter(named), None) or next((name for name in other if name == self.page.on_page.get("area")), None) or other[-1]
        news = changes.between(before.get(name), now[name])
        if not news and not named:
            return ""  # only saved anew
        found, (are, git) = plan.tileset(name), (load_gff(state)[0] for state in now[name])
        more = {"rooms": rooms_of(plan, name)} if found.interior else {}
        scene = scenes.Stage(self.page.folder, haks, None, files).area(name, plan.shown(name), are, git, found, news=news, state="live", where=Path(module).name, said=news.words, **more)
        self.page.follow(scene)
        mine = self.written.setdefault((module, name), [])
        mine.append(scene)
        for old in mine[:-KEPT]:
            (self.page.folder / "scenes" / f"{old}.json").unlink(missing_ok=True)
        del mine[:-KEPT]
        return scene
