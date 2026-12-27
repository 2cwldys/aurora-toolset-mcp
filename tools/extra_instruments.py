"""Recorded instruments for music of one's own: GeneralUser GS by S. Christian Collins, a SoundFont with a whole band and an orchestra. It is one file and no program: the library music reads it by itself.

The project has no releases, so the newest one is the newest commit that changed the file. GitHub gives each file a number that is made from all of its bytes (its git blob), and that tells whether a newer one
came whole. What was made with the old one stays as it is, for a tune is a file of its own."""
import re
import shutil
import sys
import time

import extras
from extras import NotThere, Piece, Problem, large

LIBRARY = str(extras.HERE.parent / "aurora_mcp" / "libraries" / "music")


class Instruments(extras.Extra):
    name, title, about, renews = "instruments", "The band", "Real, recorded instruments for music from words", False

    def pieces(self, size=""):
        """Its licence lies beside it, as it wants to"""
        site, one, terms = f"https://raw.githubusercontent.com/{self.pinned['repository']}/", self.pinned["file"], self.pinned["terms"]
        its = self.notes().get("newer") or {"revision": self.pinned["revision"], "size": one["size"], "checksum": one["checksum"]}
        return [Piece(f"{site}{its['revision']}/", one["file"], its["size"], its["checksum"], ""), Piece(f"{site}{self.pinned['revision']}/documentation/", terms["file"], terms["size"], terms["checksum"], "")]

    def file(self, folder=""):
        return self.home / folder / self.pinned["file"]["file"]

    def terms(self):
        return "\n".join(self.pinned["license"])

    def works(self, folder):
        """Its instruments are looked for, and one note of each is played: nobody hears it"""
        if not (file := self.file("" if folder == "program" else folder)).is_file():
            raise NotThere(f"The band isn't here yet. It would be {self.told()}.")
        recorded, soundfont = self.player()
        began = time.monotonic()
        try:
            font = soundfont.Font(file)
            silent = [kind for kind in recorded.BAND if not recorded.preset_of(font, kind) or not recorded.gain(font, kind)]
        except (soundfont.Unreadable, OSError) as err:
            raise Problem(str(err)) from None
        if silent:
            raise Problem(f"it has no {', '.join(silent)}")
        return time.monotonic() - began

    @staticmethod
    def player():
        if LIBRARY not in sys.path:
            sys.path.append(LIBRARY)
        try:
            import recorded
            import soundfont
        except ImportError as err:
            raise Problem(f"The Python here is not set up yet ({err.name} is missing). Run setup.cmd, then this again") from None
        return recorded, soundfont

    def newest(self):
        """(when it was changed, [Piece]) of a newer file, or None"""
        site, name, now = f"https://api.github.com/repos/{self.pinned['repository']}", self.pinned["file"]["file"], self.pieces()[0]
        last = extras.asked(f"{site}/commits?path={name}&per_page=1")[0]
        if (revision := last["sha"]) in now.site or not re.fullmatch(r"[0-9a-f]{40}", revision):
            return None
        one = next(one for one in extras.asked(f"{site}/contents/?ref={revision}") if one["name"] == name)
        return f"of {last['commit']['committer']['date'][:10]}", [Piece(now.site.replace(now.site.split("/")[-2], revision), name, int(one["size"]), f"git:{one['sha']}", "next")]

    def renew(self, say=print, tells=None):
        if not self.installed():
            return f"{self.title} isn't here yet."
        before = self.version()
        try:
            found = self.newest()
        except (OSError, ValueError, LookupError, StopIteration) as err:
            return f"Nobody could say whether there is a newer file for {self.title} ({getattr(err, 'reason', err)}). The one that is here goes on working."
        if not found or found[0] in self.notes().get("no good", ()):
            return f"{self.title} is up to date: {before}."
        version, (piece,) = found
        say(f"There is a newer file for {self.title}: {version}, {large(piece.size)}. It is tried first.")
        try:
            extras.engine.room(piece.size / extras.GB, self.home)
            (self.home / "next").mkdir(exist_ok=True)
            extras.engine.download(piece.name, piece.size, piece.checksum, piece.site, self.home, tells).replace(self.file("next"))
            self.works("next")
            self.file("next").replace(self.file())
            self.noted(version=version, before=before, newer={"revision": piece.site.split("/")[-2], "size": piece.size, "checksum": piece.checksum})
            return f"{self.title} is now {version}. It was tried first. New tunes are played with it, and those that you have stay as they are."
        except (Problem, OSError) as err:
            self.noted(**{"no good": [*self.notes().get("no good", ()), version][-20:]})
            return f"{self.title} {version} was no good here: {err}. The old one stays, and that one isn't tried again."
        finally:
            for name in ("next", "download"):
                shutil.rmtree(self.home / name, ignore_errors=True)

    def used(self, words):
        """Half a minute of music from these words"""
        recorded, soundfont = self.player()
        import composer
        import tracks
        file = self.home / "tried" / f"{time.strftime('%Y%m%d-%H%M%S')}.mp3"
        data = tracks.mp3(recorded.RATE, recorded.played(composer.composed(words, 1, 30)[0], soundfont.Font(self.file())))
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
        return str(file)


here = Instruments()
