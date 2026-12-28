"""Playing it together: a module's haks where the games of others get them by themselves. The folder is the engine's nwsync.py; here are the words, and what is left for the user to do"""
import re
from pathlib import Path

import allowed
import hakbox
import nwsync
import release
from sharing import plural
from shelf import bench, for_whom

SECOND = r"\bdelta ?-?patch\w*|\b(?:without|no|not? (?:use|want|like)) nwsync\b|\bdevelopment folder\b"  # the user wants the other way
LOOK = r"\b(?:check|look (?:at|over)|(?:doesn't|does not|don't|do not|didn't|won't|not|isn't|never|stopped) (?:work|download|get|join|load)\w*|can'?t (?:join|download|get|play)|what is wrong|why)\b"
TIDY = r"\b(?:clean|tidy)\b|\bold (?:files|lists)\b"
AT_HOME = r"://(?:localhost|127\.|10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.|\[?::1)"
FIRST = "Let one friend try it before all of them come."
OTHER_WAY = 'If they prefer not to use NWSync or can\'t get it to work: DeltaPatcher brings friends the files of your haks instead, play_with_friends("with DeltaPatcher").'


def address_in(what):
    found = re.search(r"https?://[^\s\"'<>]+", what)
    return re.sub(r"(?:/latest)?/*$", "", found[0].rstrip(".,;:!?)")) if found else ""


def notes():
    return bench.data / "nwsync.json"


def answer(what, module):
    parcel, name = release.Parcel(module), Path(module).stem.removesuffix("_agent")
    if not parcel.haks and not parcel.tlk:
        return (f"{name} has no haks and no .tlk, so your friends need nothing but the game, and neither NWSync nor anything else has to be set up. "
                f"The server gets the module alone: nwserver -module \"{name}\". Friends outside of your network reach it if port 5121/udp is open in the router.")
    if re.search(SECOND, what, re.I):
        return second_way(parcel, name, address_in(what))
    folder = allowed.WORKSPACE / "nwsync" / name
    if re.search(TIDY, what, re.I) and (folder / "latest").is_file():
        return cleaned(name, folder)
    if re.search(LOOK, what, re.I) and (folder / "latest").is_file():
        return looked_over(parcel, name, folder, address_in(what))
    return first_way(parcel, name, folder, address_in(what))


def megabytes(size):
    return f"{size / 1e6:.1f} MB" if size >= 1e5 else f"{max(1, round(size / 1e3))} KB"


def server_line(name, address, listed):
    return f'nwserver -module "{name}" -nwsyncurl {address or "ADDRESS"} -nwsynchash {listed} -reloadwhenempty 0'


def first_way(parcel, name, folder, address):
    wrong, _, only_here = release.check(parcel)
    made = nwsync.publish(parcel, folder, notes(), address)
    address = release.remembered(notes())[str(folder)].get("address", "")
    where = address or "ADDRESS"
    others = [hak for hak, path in nwsync.haks_of(parcel) if path != hakbox.games_own(hak) and not hakbox.ours(path)]
    loose = sorted({path.name for paths in only_here.values() for path in paths})
    said = [f"Ready: {made.folder}",
            f"It holds {plural(made.files, 'file')} of {', '.join([f'{hak}.hak' for hak in map(str.lower, parcel.haks)] + [f'{parcel.tlk}.tlk'] * bool(parcel.tlk))}: {megabytes(made.size)}, packed {megabytes(made.packed)}, "
            f"{made.fresh or 'none'} of them new. Each was read back and is right. The module itself isn't in it, it stays on the server.",
            FIRST, "", for_whom("WHAT IS LEFT FOR THE USER, tell them each step:", "WHAT IS LEFT TO DO:")]
    if not address:
        said.append("0. An address: any web space that hands out plain files. " + for_whom("Ask the user for it, then play_with_friends(\"my address is https://...\") puts it into the line below.",
                                                                                         "Write it down above, and it stands in the lines below."))
    elif re.search(AT_HOME, address):
        said.append(f"0. {address} is reached only from {for_whom("the user's", 'your')} own network. Friends elsewhere need an address on the internet.")
    said += [f"1. Everything in that folder goes to the web space, as it is: first data, then manifests, and latest at the end. Then {where}/latest shows {made.hash} in a browser.",
             f"2. The server has the module and its haks in its own folders, as always, and is started with: {server_line(name, address, made.hash)}",
             "3. -reloadwhenempty 0 has to be there (or reload-when-empty = false under [server] in the server's settings.tml). By default the server loads its module anew when the last player has left, and then no longer "
             "tells anybody where the files are: a friend who comes alone downloads everything, comes back, and is turned away.",
             "4. Friends choose the server in the game, and the game gets the files before they enter. From outside of the network port 5121/udp has to be open in the router.",
             f"After each change of a hak: {for_whom('save, the same call again', 'this once more')}, send what is new, and start the server with the new number. Friends get only what changed."]
    said += [""] * bool(wrong or made.known or others or loose)
    said += [f"MISSING OR BROKEN: {one}" for one in wrong[:6]] + [f"Note: {one}." for one in made.known]
    if loose:
        said.append(f"LOOK: friends don't get what lies only in {for_whom("this user's", 'your')} own folders: {', '.join(loose[:12])}. It has to be in a hak{for_whom(' (make_hak)', '')}.")
    if others:
        said.append(f"Not made with this tool: {', '.join(others)}. If somebody else made them, ask {for_whom('the user', 'them')} whether they may be passed on: this puts their files on the internet.")
    return "\n".join([*said, *for_whom(["", OTHER_WAY], [])])


def cleaned(name, folder):
    """What only older lists named goes here, and the user gets the names of what can go on the web space"""
    gone, much = nwsync.tidy(folder, notes())
    if not gone:
        return f"There is nothing old in {folder}: every file belongs to the list {nwsync.newest(folder)}."
    names = folder.with_name(f"{name} old files.txt")
    names.write_text("\n".join(gone) + "\n", "utf-8")
    return "\n".join([f"Cleaned up: {folder}. {plural(len(gone), 'file')} of older lists {'is' if len(gone) == 1 else 'are'} gone, {megabytes(much)}. What friends need now is all there.",
                      f"On the web space the same files can go, once the server was started with -nwsynchash {nwsync.newest(folder)}: before that it still names the old list, and friends would be turned away. Their names: {names}"])


def looked_over(parcel, name, folder, address):
    """What can be seen from here if it doesn't work, and what only the user can see"""
    known, listed = release.remembered(notes()).get(str(folder), {}), nwsync.newest(folder)
    where, again = address or known.get("address") or "ADDRESS", for_whom(' with play_with_friends("let my friends play this")', "")
    if wrong := nwsync.faults(folder):
        return f"The folder {folder} is damaged: {'; '.join(wrong[:6])}{f' and {len(wrong) - 6} more' if len(wrong) > 6 else ''}. Make it anew{again} and send it again."
    said = [f"The folder {folder} is whole: every file of the list {listed} was read back and is right."]
    if other := nwsync.behind(parcel, folder):
        said.append(f"BUT it is older than the haks: {plural(len(other), 'file')} changed since then ({', '.join(other[:6])}{' ...' if len(other) > 6 else ''}). Make it anew{again}, or friends see "
                    "something else than the server.")
    said += [for_whom("The rest only the user can see. Go through it with them, in this order:", "THE REST ONLY YOU CAN SEE:"),
             f"1. {where}/latest in a browser shows exactly {listed}. If not: the folder isn't there, lies one folder deeper, or an old one is still there.",
             f"2. {where}/manifests/{listed} is offered as a file. If the first works and this doesn't, the web space refuses files without an ending: allow them in its settings, or take another one.",
             f"3. The server was started with: {server_line(name, where, listed)}",
             "4. It works for the first friend and not for one who comes alone later: that is the reload when empty, so -reloadwhenempty 0 is missing.",
             "5. Nobody even sees the server: that isn't NWSync. Port 5121/udp has to be open in the router."]
    return "\n".join([*said, *for_whom([OTHER_WAY], [])])


def second_way(parcel, name, address):
    folder = allowed.WORKSPACE / "development" / name
    files = nwsync.loose(parcel, folder, notes())
    project = re.sub(r"[^\w .()-]+", "_", name)[:60]
    said = [f"Prepared for DeltaPatcher: {folder}, with {plural(len(files), 'file')} from the module's own haks. Nothing of DeltaPatcher was run, and NWSync stays the better way: with it friends install nothing.",
            f"Friends get the haks themselves once, {for_whom('with make_release', 'with File > Pack it for players')}, and from then on each change this way. New texts of a .tlk don't come along: they need it packed anew. {FIRST}", "",
            for_whom("The program: git submodule update --init --depth 1 submodules/deltapatcher, or finished from https://github.com/2cwldys/deltapatcher/releases/latest. The user starts it, or says that you may. What has to be called:",
                     "The program is here: https://github.com/2cwldys/deltapatcher/releases/latest\nWHAT IS CALLED WITH IT:"),
            f'  deltapatcher project new "{project}"',
            f'  deltapatcher --project "{project}" config set publish_src="{folder}" install_folder=development public_url={address or "ADDRESS"}',
            f'  deltapatcher --project "{project}" release --version 1.0 --to local      (tries it on this computer; --to sftp sends it to a server)',
            f'  deltapatcher project export "{project}" --out "{project}.deltapatch"',
            'Friends open that .deltapatch and choose their folder "Neverwinter Nights": the files go into its folder development, which the game takes before everything else, in every module. Who plays something else empties '
            "it first.", f"After each change: {for_whom('this call again', 'this once more')}, then release with the next version."]
    return "\n".join(said)
