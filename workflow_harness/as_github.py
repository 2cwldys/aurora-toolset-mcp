"""Runs a test file as GitHub's computers do: as_github.py FOLDER windows|linux FILE [names of tests]
Always without the game, wherever it is installed here. linux: file names and Node.js as the server has them there, where it runs through Wine."""
import os
import runpy
import sys
from pathlib import Path

GAME = ("NWN_ROOT", "NWN_HOME", "NWN_USER_DIRECTORY")


def only_if_told(real, *told):
    """The game is found only where a test itself says that it is"""
    def find(*args, **kwargs):
        if any(os.environ.get(name) for name in told):
            return real(*args, **kwargs)
        raise FileNotFoundError(f"Could not locate NWN; try setting {told[0]}")
    find.cache_clear = getattr(real, "cache_clear", lambda: None)  # a test that says another folder wants to forget the one before
    return find


def forget():
    for name in GAME:
        os.environ.pop(name, None)


def main(root, system, file, names):
    here = (Path(sys.prefix).parent / "aurora_mcp").resolve()
    folders = [root / "aurora_mcp", (root / file).parent]
    # what isn't in that folder must be missing there, too, and not come from the one that this Python belongs to
    sys.path[:] = [*map(str, folders), *(path for path in sys.path if Path(path).resolve() not in (here, Path(__file__).resolve().parent))]
    os.environ.setdefault("AURORA_TURN", "1")  # as within a turn: a test never waits in the line for heavy work
    forget()
    import find_game  # noqa: F401  it looks for the game, and tells the others by the environment
    forget()
    from nwn import environ
    environ.get_install_directory = only_if_told(environ.get_install_directory, "NWN_ROOT")
    environ.get_user_directory = only_if_told(environ.get_user_directory, "NWN_HOME", "NWN_USER_DIRECTORY")
    if system == "linux":
        os.environ["WINEPREFIX"] = "Z:/home/runner/.wine"
        import outside
        outside.here, outside.which = lambda: True, lambda *programs: f"/usr/bin/{programs[0]}"
    sys.argv = [file, *names]
    runpy.run_path(str(root / file), run_name="__main__")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], sys.argv[4:])
