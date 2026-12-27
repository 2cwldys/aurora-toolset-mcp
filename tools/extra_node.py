"""Node.js, which runs the window of our own toolset (toolset/). toolset.cmd asks for it on a computer that has none; whoever has Node.js 22 or newer keeps theirs, and nothing is fetched.

It lies in the folder node/ beside this file and is only used by this project. A newer one comes with an update of this project, not by itself: only a page of this computer is ever shown with it."""
import re
import time

import extras
import outside
import turns
from extras import NotThere, Piece, Problem

SITE = "https://nodejs.org/dist"


class Node(extras.Extra):
    name, title, about, renews = "node", "Node.js", "Runs the window of our own toolset. Only for a computer that has none", False

    def pieces(self, size=""):
        one = self.pinned["program"]
        return [Piece(f"{SITE}/{self.pinned['version']}/", one["file"], one["size"], one["checksum"], "program")]

    def unfit(self):
        return "On Linux Node.js comes from your package manager." if outside.here() else ""

    def program(self, folder="program"):
        return next(iter(sorted((self.home / folder).rglob("node.exe"))), None)

    def says(self, folder="program"):
        """The version that it gives itself"""
        if not (program := self.program(folder)):
            raise NotThere(f"Node.js isn't here yet. It would be {self.told()}.")
        done = self.started([program, "--version"], "Node.js: its version", timeout=60, folder=self.home, kind=turns.SMALL)
        if not re.match(r"v\d+\.", done.stdout or ""):
            raise Problem(f"Node.js doesn't run: {(done.stderr or done.stdout or 'it says nothing').strip()[:300]}")
        return done.stdout.strip()

    def works(self, folder):
        began = time.monotonic()
        self.says(folder)
        return time.monotonic() - began

    def used(self, words):
        return f"Node.js {self.says()} runs."


here = Node()
