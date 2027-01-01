"""Programs and models of other people that a library uses if the user wants them, such as a painter or natural voices: the extras in tools/. Nobody waits for them. They are fetched beside the talk, once,
after the user's yes, and once a week each of them looks for a newer one of itself.

    painter = fetching.Fetched("pictures", net="painter", updates="image updates")   once in the library. net: one of its online, updates: one of its settings
    painter.it            what tools/extra_pictures.py can do. It is only opened when somebody needs it: most talks never do
    painter.lacks()       it isn't here, and could be. Then the tool asks the user first: @here.tool(asks=("painter", lambda given: painter.lacks()))
    painter.costs()       "7.2 GB from github.com and huggingface.co", for an offer, or "" if it is here
    painter.meanwhile()   "" if it is here. Else it is on its way from now on, and this says what to tell the user until then
    painter.keeps_up()    after it was used: is it time to look for a newer one?
    painter.told()        for shelf.NEWS: a newer one was taken, or was no good"""
import importlib
import sys
import threading
import time
from pathlib import Path

import allowed
import progress
import settings

TOOLS = Path(__file__).resolve().parent.parent / "tools"
WAITS = 20  # seconds that a call waits for it before it says how far that is


class Download:
    """It is fetched, and used once to see whether it works, in a thread of its own"""
    def __init__(self, it):
        self.it, self.whole, self.trouble, self.over = it, it.to_download(), "", False
        self.name, self.done, self.before = "", 0, 0
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            self.it.install(tells=self.tells)
        except Exception as err:  # it is told in the next answer, whatever it is
            self.trouble = str(err) or type(err).__name__
        self.over = True

    def tells(self, name, done, size, *words):
        if name != self.name:
            self.before, self.name = self.before + self.done, name
        self.done = done

    def told(self):
        if not self.whole:  # all of it is here, and its own text is a newer one
            return "being built on this computer"
        by, unit, digits = (1e9, "GB", 1) if self.whole >= 0.95e9 else (1e6, "MB", 0)
        return f"being fetched, {(self.before + self.done) / by:.{digits}f} of {self.whole / by:.{digits}f} {unit} so far"


class Fetched:
    """One of the extras, as a library uses it"""
    def __init__(self, name, net, updates=""):
        self.name, self.net, self.updates = name, net, updates
        self.extra = self.download = self.renewing = None
        self.found = []  # what became of looking for a newer one, until it is told

    @property
    def it(self):
        if not self.extra:
            if (folder := str(TOOLS)) not in sys.path:
                sys.path.append(folder)
            self.extra = importlib.import_module(f"extra_{self.name}").here
        return self.extra

    def named(self):
        """In the middle of a sentence: "the painter", "Moonglow" """
        title = self.it.title
        return title[0].lower() + title[1:] if title.startswith("The ") else title

    def lacks(self):
        return not self.it.installed() and not self.it.unfit()

    def costs(self):
        return self.it.costs() if self.lacks() else ""

    def meanwhile(self):
        if self.download and self.download.over:
            trouble, self.download = self.download.trouble, None
            if trouble:
                return f"{self.it.title} isn't ready: {trouble}"
        if not self.download:
            if self.it.installed():
                return ""
            if why := self.it.unfit():
                return f"{why} So go on without."
            allowed.online(self.net)
            self.download = Download(self.it)
        until = time.monotonic() + WAITS
        while time.monotonic() < until and not self.download.over:
            progress.say(f"{self.it.title} is {self.download.told()}")
            time.sleep(0.5)
        return self.meanwhile() if self.download.over else (f"{self.it.title} is {self.download.told()}. That goes on by itself: tell the user, go on with something else, and call "
                                                            "this again in a few minutes.")

    def keeps_up(self):
        """Once a week, beside the talk. The user has allowed that with the first yes, here or in the window of its script"""
        if self.updates and settings.of(self.updates) != "on" or self.renewing and self.renewing.is_alive() or not self.it.is_due() or not (allowed.may_go_online(self.net) or self.it.notes().get("weekly")):
            return
        self.renewing = threading.Thread(target=lambda: self.found.append(self.it.renew(lambda words: None)), daemon=True)
        self.renewing.start()

    def told(self):
        if not any("is now" in one or "was no good" in one for one in self.found):
            return ""
        out, self.found[:] = " ".join(self.found), []
        return out
