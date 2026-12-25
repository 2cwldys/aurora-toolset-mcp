"""NWNX for servers: what this library brings along"""
import nwnx
from shelf import Library, Net, Place, bench

here = Library(
    __file__, "1.0", "a Linux server with NWNX: find its functions and events, get its include files, prepare, start and stop a server, read its log",
    words=r"\b(?:nwnx\w*|(?:dedicated |linux |game |my |a )servers?|docker)\b",
    online={"server": Net("start game server", "start a server for your module on Linux, which downloads that server and opens a port for players",
                          "The Aurora agent wants to start a server for your module on this computer. The first time that downloads the game's server and NWNX with Docker (about 300 MB), and it "
                          "opens a port for players. Is that all right?")},
    places={"nwnx": Place("nwnx", ".", ".nss", "functions for servers")})


@here.tool(asks=("server", lambda given: nwnx.starts(given["what"])))
def nwnx_server(what: str, module: str = "") -> str:
    """Run a module on a Linux server with NWNX:EE, which adds script functions and events. what, in the user's words: "run my module for 20 players, port 5122, called \\"Old Harbor\\"", "stop",
    "what went wrong", "get the includes", "check my scripts", "which function renames players?", "when a player drops an item". Read guide('nwnx') before you write such a script.
    Without module: the open one."""
    session = bench.open_now()
    path = bench.saved_one(module) if module or session else None
    return nwnx.answer(what, path, lambda files: bench.jobs().imported(files, bench.data / "import", ours=False), session.module.stem if session else "")
