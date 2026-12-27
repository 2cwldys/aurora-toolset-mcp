"""Which program has the module open, and all that the engine asks of it. The engine plans, draws, checks and remembers by itself, on files. Only what happens to the module that is open needs a program for
modules, an editor, and only by the names that stand in here. So every tool and every library works with each of them, and none asks which one it is.

    an Editor    the program: whether this computer has it, open that file, close it again
    a Session    a module that is open in it, what now() gives: its files as they are saved, what the editor asks, save
    its jobs     whole pieces of work in that module, what jobs() gives: a jobs.Jobs that does them its way

The first one is the Aurora toolset, worked in its windows: toolset.py. The second needs no program at all and writes into the files: byfiles.py. A library can bring one more:

    editors.EDITORS.append(Lanternmaker())

The user chooses with the setting "editor", by its name.

What each name is for, how to add an editor, and why the cut lies here: docs/ENGINE.md, "Editors". Engine."""
from shelf import Hook

EDITORS = Hook("editors.EDITORS", tools=False)  # an Editor each, also the engine's own ones. The first is the usual one


class NotThere(LookupError):
    """The module that was asked for is not the one that is open in the editor, in words for the agent"""


def chosen(said, runs=False):
    """The editor of that name -> (it, "" or why it is another one). If this computer doesn't have it, the first one without windows is taken, for that needs nothing. LookupError if nobody is there.
    runs: it is open already, so nobody asks where it is"""
    wanted = next((one for one in EDITORS if one.name == said), EDITORS[0])
    if runs or not (missing := wanted.lacking()):
        return wanted, ""
    if other := next((one for one in EDITORS if not one.windows and not one.lacking()), None):
        return other, f"{missing} So this is done with {other.title}: {other.about}."
    raise LookupError(missing)


class Editor:
    """A program for modules. There is one object for all of them, so it keeps nothing about any module: that is what a Session is for"""
    name = ""        # one small word, by which it is called
    title = ""       # in the middle of a sentence: "the Aurora toolset"
    about = ""       # what speaks for it, and what it lacks, in one line for the user, who chooses by it
    windows = False  # whether the tools that click, type and read forms find something to work on
    in_one_go = False  # whether all that a call brings comes into the module together at the usual pace, too, as in fast mode: nobody could watch how one thing comes after the other

    def lacking(self):
        """"" if this computer has it, else what is missing and what the user can do about that"""
        raise NotImplementedError

    def running(self):
        """Whether it runs already, with whatever module. Then no other one can be opened in it"""
        return False

    def holds(self, module):
        """Whether it has this file open right now, whoever opened it. Then nobody else may write into it"""
        return False

    def refuses(self, tool):
        """A tool for hands, which clicks, types or reads forms: "" if it can work in here, else why not, what does its work here, and who can"""
        return ""

    def shows(self, session):
        """Whether that module is still open in it. Somebody may have closed it meanwhile"""
        return True

    def opened(self, module, data, attach=False, mouse=False):
        """Opens this file, which nobody else has open -> a Session. data: the folder for what is known on this computer. attach: it is open in there already, or NotThere. mouse: with the mouse of the user"""
        raise NotImplementedError

    def ready(self, session):
        """Waits until the module can be worked on -> whether it can. False also if the editor asks something first"""
        return True

    def cut_off(self, session, asked):
        """asked: what the editor wants to know before it opens the module. Is that about a session that was cut off, then this keeps what was left of it and goes on -> where that lies, or None"""

    def jobs(self, session, tileset, fit):
        """-> the jobs.Jobs of that module. tileset(area) -> its Tileset, fit(area) looks straight down on it"""
        raise NotImplementedError

    def closed(self, session, keep):
        """Closes the module. keep: what isn't saved yet is saved, else it is lost -> what was asked on the way and how it was answered, or "" """
        raise NotImplementedError

    def gone(self, session):
        """Waits until it has let go of the file and all haks, and clears away what it leaves behind -> whether it has"""
        return True


class Session:
    """A module that is open in an editor. A tool gets it from now(), a library from bench.now(). What it says of the module is what is saved, never what a window shows"""
    editor = None   # the Editor in which it is open
    module = None   # its file
    check = None    # a module_check.ModuleCheck of that file: files(), fields("hall.are", "Name"), inspect(...), verify_...
    desktop = None  # where the tools that click, type and read forms work. An editor without windows has something there that says so

    def areas(self):
        """[the file name of each area]"""
        raise NotImplementedError

    def front_area(self):
        """The area that the user sees, or None"""

    def show_area(self, area):
        """The user sees this one from now on"""

    def question(self):
        """What the editor wants to know before it goes on: (title, text, [the buttons]), or None"""

    def save(self):
        """Everything goes into the file -> (whether it did, what to say about it or what was in the way)"""
        raise NotImplementedError

    def nothing_to_save(self, seconds=0):
        """Whether the file holds everything already. seconds: how long to look, for a change may take a moment to show"""
        return True

    def edits(self, script):
        """Where there is no window for scripts: this one is meant by write_script and compile_script from now on"""

    def verdict(self, script, within=15):
        """What the compiler said about it, as compiler.result gives it, or None as long as it says nothing"""

    def save_often(self):
        """Asked after each step of the agent: saves if it is time for that -> whether it did"""
        return False
