"""The secret scan: nothing goes out that is nobody's business. It looks for keys and passwords, e-mail and network addresses, folders with somebody's name in them, the names of this computer and
its user, files that never belong into a project, and what pictures carry hidden inside. The commits count, too: their text, and the addresses of who made them.

    check [--base COMMIT]   everything in the newest commit, and every line and commit since the base, also what was taken out again: it would be public all the same
    look FILE ...           the same for files as they lie here
    history                 everything that was ever committed
    fix                     mends in this folder what a program can mend: folders and addresses get harmless ones, hidden data leaves the pictures, files that don't belong here leave git, not the disk.
                            Look at the changes, then commit them. For the rest it says what helps

What it finds is only hinted at: GitHub's logs are public, so the answer itself would be a leak.
Is something meant to be public? A line in public_on_purpose.txt says so, with the reason.
Words of your own that must never get out, such as another name of yours: one on each line of .git/private_words.txt. Git can't publish that file, and it counts for every worktree.

Needs only Python and git."""
import argparse
import functools
import ipaddress
import math
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OTHERS = re.compile(r"^(vendor/|previewer/three/|submodules/|.*/node_modules/|.*requirements\.lock$|.*package-lock\.json$)")  # work of others, as they published it: only keys count there
PUBLIC = "workflow_harness/public_on_purpose.txt"
PICTURES = (".jpg", ".jpeg", ".png", ".webp", ".gif")
BINARY = (".whl", ".zip", ".ncs", ".exe", ".dll", ".ico", ".mp4", ".ttf", ".woff2", *PICTURES)
NOBODY = {"public", "default", "you", "your", "yours", "user", "users", "username", "name", "yourname", "me", "somebody", "someone", "anybody", "runner", "runneradmin", "root", "admin", "owner", "player",
          "agent", "test", "x", "all", "linuxbrew", "steam", "steamuser", "administrator"}
STAND_IN = re.compile(r"example|your|dummy|sample|placeholder|changeme|xxxx|\*\*\*|<|\$\{|%\w+%|made.?up|not.?real|0123456789|abcdef", re.I)
DOCUMENTS = [ipaddress.ip_network(net) for net in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32")]  # kept free for examples
KEY_HELPS = "Make it invalid where it was made: once it was in a commit it may have been seen. Then take it out, and read it from an environment variable or a file that git ignores"


class Kind(NamedTuple):
    name: str
    looks: re.Pattern
    helps: str
    fits: object = None     # says of a hit whether it really is one
    instead: str = ""       # what fix writes there
    by_others: bool = False  # counts in the work of others, too
    counts: bool = True      # else it is only said


class Leak(NamedTuple):
    kind: Kind
    where: str
    hint: str


def random_enough(text):
    """Keys look like chance, words and names don't"""
    share = [n / len(text) for n in Counter(text).values()]
    return -sum(p * math.log2(p) for p in share) > 3 and bool(re.search(r"\d", text)) and bool(re.search(r"[A-Za-z]", text)) and not STAND_IN.search(text)


def mail(hit):
    name, _, place = hit[0].lower().partition("@")
    if re.search(r"://[^/\s]*$", hit.string[max(0, hit.start() - 60):hit.start()]):  # https://a:b@example.com is an address on the web, with a kind of its own
        return False
    if name in ("n", "r", "t") and hit.string[:hit.start()].endswith("\\"):  # "\n@unittest.skip" in a text is the end of a line and what Python calls a decorator
        return False
    return not (name in ("noreply", "no-reply", "git") or place.endswith("noreply.github.com") or re.search(r"(^|\.)example\.\w+$|\.(example|invalid|test|localhost|local)$", place))


def network(hit):
    try:
        one = ipaddress.ip_address(hit[0])
    except ValueError:
        return False
    before = hit.string[max(0, hit.start() - 24):hit.start()]
    return not (one.is_loopback or one.is_unspecified or one.is_multicast or one.is_reserved or any(one in net for net in DOCUMENTS if net.version == one.version)
                or hit[0].startswith("255.") or re.search(r"(version|build|\bv|==|>=|~=|release)\W{0,3}$", before, re.I))  # a version with four numbers looks the same


def card(hit):
    """Of a real network card: not all zeros, and none of those that are kept free for examples"""
    one = hit[0].lower().replace("-", ":")
    return len({*one.split(":")}) > 2 and not one.startswith("00:00:5e:00:53:")


def person(hit):
    """Whether a folder's name can be somebody's: no <name>, no %USERNAME%, and no pattern of a program"""
    name = re.match(r"(\w[\w.-]*)([+*?{(]?)", hit[1] or hit[2])
    return bool(name) and not name[2] and name[1].rstrip(".").lower() not in NOBODY


def key(name, pattern, **more):
    return Kind(name, re.compile(pattern), KEY_HELPS, more.pop("fits", lambda hit: not STAND_IN.search(hit[0])), by_others=True, **more)


KINDS = [
    key("private key", r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----", fits=None),
    key("key of GitHub", r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{50,})"),
    key("key of an AI service", r"\bsk-(?:ant-|proj-|or-)?[A-Za-z0-9_-]{24,}", fits=lambda hit: random_enough(hit[0][3:])),
    key("key of Hugging Face", r"\bhf_[A-Za-z0-9]{30,}"),
    key("key of AWS", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    key("key of Google", r"\bAIza[\w-]{35}"),
    key("key of Slack", r"\bxox[abeprs]-[A-Za-z0-9-]{10,}|hooks\.slack\.com/services/T\w+/B\w+/\w+"),
    key("key of Discord", r"discord(?:app)?\.com/api/webhooks/\d{15,}/[\w-]{40,}|\b[MNO][\w-]{23,25}\.[\w-]{6}\.[\w-]{27,}", fits=lambda hit: random_enough(hit[0])),
    key("key of a package index", r"\bnpm_[A-Za-z0-9]{36}\b|\bpypi-[\w-]{50,}"),
    key("key of a shop", r"\b[rs]k_live_[0-9A-Za-z]{20,}"),
    key("key of Telegram", r"\b\d{8,10}:AA[\w-]{33}\b"),
    key("signed token", r"\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}"),
    key("address with a password", r"\b[a-z][a-z0-9+.-]*://[^\s/:@\"'`]+:([^\s/@\"'`]{3,})@[\w.-]+", fits=lambda hit: not STAND_IN.search(hit[0]) and hit[1].lower() not in ("password", "pass", "pw", "token", "secret")),
    key("password", r"(?i)\b(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key)[\"']?\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']", fits=lambda hit: random_enough(hit[1])),
    Kind("e-mail address", re.compile(r"(?<![\w.+/%-])[\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![\w@-])"), "Take it out. For commits: GitHub's address without a mailbox, NUMBER+NAME@users.noreply.github.com", mail,
         "you@example.com"),
    Kind("network address", re.compile(r"(?<![\w.:-])(?:\d{1,3}\.){3}\d{1,3}(?![\w.-]|:\d*\.)|(?<![\w:])(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}(?![\w:])"), "Take it out, or use one that is kept free for examples: 192.0.2.1", network,
         "192.0.2.1"),
    Kind("address of a network card", re.compile(r"(?<![\w:-])(?:[0-9a-fA-F]{2}([:-]))(?:[0-9a-fA-F]{2}\1){4}[0-9a-fA-F]{2}(?![\w:-])"), "Take it out, or use one that is kept free for examples: 00:00:5E:00:53:01", card, "00:00:5E:00:53:01"),
    Kind("folder with somebody's name", re.compile(r"(?i)(?:\b[a-z]:|/mnt/[a-z]|/[a-z])?[\\/]{1,4}(?:users|home)[\\/]{1,4}([^\\/\s\"'`<>|:,;)\]\x00-\x1f]+)|\b[a-z]--users-([a-z0-9]+)"),
         "Write %USERPROFILE%, ~ or C:\\Users\\you instead", person),
]
OWN = Kind("word of yours that must not get out", re.compile(r"$^"), "Take it out. It is your user name, the name of this computer, or a line of .git/private_words.txt")
NEVER = Kind("file that never belongs here", re.compile(r"(?i)(^|/)(\.env(\.(?!example$|sample$)[\w.]+)?|id_(rsa|dsa|ecdsa|ed25519)|credentials[\w.-]*\.json|\.netrc|\.pypirc|settings\.local\.json|private_words\.txt|talk\.jsonl)$"
                                                             r"|\.(pem|pfx|p12|kdbx|ppk|jks|keystore|dmp|mdmp|bundle|sqlite|log|mod|hak|erf|bic|tlk)$"),
             "git rm --cached FILE takes it out of git and leaves it on the disk. Then a line in .gitignore", by_others=True)
IGNORED = Kind("file that .gitignore names", re.compile(r"$^"), "Somebody added it by force. git rm --cached FILE takes it out of git and leaves it on the disk")
HIDDEN = Kind("data hidden in a picture", re.compile(r"$^"), "leaks.py fix takes it out, the picture stays as it is")
AUTHOR = Kind("address of yours in a commit", re.compile(r"$^"),
              'git config user.email NUMBER+NAME@users.noreply.github.com, then, for commits that nobody has yet: git rebase --exec "git commit --amend --no-edit --reset-author" BASE')
THEIRS = Kind("address of somebody else in a commit", re.compile(r"$^"), "It is their choice, and public with their commit. Tell them if they may not know it", counts=False)


def git(*args, given=None, check=True):
    return subprocess.run(["git", "-C", str(ROOT), *args], input=given, capture_output=True, check=check).stdout


@functools.lru_cache
def on_purpose():
    """{(file or "", what in lower case)} of public_on_purpose.txt: "what | why" or "file: what | why". A star at the end of a file stands for the rest.
    The message of one commit is commits/ and its first eight signs, with a star. All messages at once would be too much for a word that is private everywhere else"""
    path, out = HERE / Path(PUBLIC).name, set()
    for line in path.read_text("utf-8").splitlines() if path.is_file() else ():
        if line.strip() and not line.startswith("#"):
            what, _, why = line.partition(" | ")
            if not why.strip():
                raise SystemExit(f"public_on_purpose.txt: a reason is missing: {what}")
            file, _, value = what.rpartition(": ")
            out.add((file.strip(), value.strip().lower()))
    return out


def meant(path, what):
    """Whether public_on_purpose.txt has a reason for it. There itself it stands, too"""
    return any((not file or file == path or path == PUBLIC or file.endswith("*") and path.startswith(file[:-1])) and what.lower() == value for file, value in on_purpose())


@functools.lru_cache
def own_words():
    """A pattern for what only this computer knows, or None: on GitHub nobody is at home"""
    if os.environ.get("GITHUB_ACTIONS"):
        return None
    words = {os.environ.get(name, "") for name in ("USERNAME", "USER", "LOGNAME", "COMPUTERNAME", "HOSTNAME")}
    words = {word for word in words if len(word) > 3 and word.lower() not in NOBODY}
    try:
        folder = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip())
        words |= {line.strip() for line in (folder / "private_words.txt").read_text("utf-8").splitlines() if line.strip() and not line.startswith("#")}
    except (OSError, subprocess.CalledProcessError):
        pass
    return re.compile("|".join(rf"(?<![A-Za-z0-9]){re.escape(word)}(?![a-z])" if len(word) < 6 else re.escape(word) for word in sorted(words, key=len, reverse=True)), re.I) if words else None


def own_addresses():
    """What git writes into commits made here"""
    return {line.strip().lower() for line in git("config", "--get-all", "user.email", check=False).decode("utf-8", "replace").splitlines()}


def hint(text):
    """Enough to find it, too little to use it: a short name shows nothing at all"""
    seen = text[:min(3, len(text) // 5)]
    return f"{seen}{'... ' if seen else ''}({len(text)} characters)"


def in_text(text, path, where=None):
    """[Leak] in a text. where(position) -> how to say the place"""
    others = bool(OTHERS.search(path))
    where = where or (lambda at: f"{path}:{text.count(chr(10), 0, at) + 1}")
    for kind in KINDS:
        if others and not kind.by_others:
            continue
        for hit in kind.looks.finditer(text):
            if (not kind.fits or kind.fits(hit)) and not meant(path, hit[0]):
                yield Leak(kind, where(hit.start()), hint(next((part for part in hit.groups()[::-1] if part and len(part) > 1), hit[0])))
    if (words := own_words()) and not others:
        for hit in words.finditer(text):
            if not meant(path, hit[0]):
                yield Leak(OWN, where(hit.start()), "")


# ---- pictures: the parts of a file that nobody sees ----
def parts_of(data):
    """[(name, start, end, does it carry hidden words?)] of a .jpg, .png, .webp or .gif, or None if it is something else"""
    out = []
    if data[:2] == b"\xff\xd8":
        at = 2
        while at + 4 <= len(data) and data[at] == 0xFF and data[at + 1] != 0xDA:
            size = 2 + int.from_bytes(data[at + 2:at + 4], "big")
            out.append((f"APP{data[at + 1] - 0xE0}" if 0xE0 <= data[at + 1] <= 0xEF else "COM" if data[at + 1] == 0xFE else "", at, at + size, data[at + 1] in (0xE1, 0xED, 0xFE)))
            at += size
        return [*out, ("", at, len(data), False)]
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        at = 8
        while at + 12 <= len(data):
            size, name = 12 + int.from_bytes(data[at:at + 4], "big"), data[at + 4:at + 8].decode("latin-1")
            out.append((name, at, at + size, name in ("tEXt", "zTXt", "iTXt", "eXIf")))
            at += size
        return out
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        at = 12
        while at + 8 <= len(data):
            size, name = 8 + int.from_bytes(data[at + 4:at + 8], "little"), data[at:at + 4].decode("latin-1")
            size += size % 2
            out.append((name, at, at + size, name in ("EXIF", "XMP ")))
            at += size
        return out
    return [] if data[:3] == b"GIF" else None


def in_picture(data, path):
    """Words hidden in a picture that tell something: a camera's data at all, and any text with an address, a folder or a name in it"""
    import zlib
    for name, start, end, hidden in parts_of(data) or ():
        if not hidden:
            continue
        inside = data[start:end]
        if name == "zTXt":
            try:
                inside += zlib.decompress(inside[8:-4].split(b"\0", 1)[1][1:])
            except (zlib.error, IndexError):
                pass
        if name in ("eXIf", "EXIF") or name == "APP1" and inside[4:8] == b"Exif":
            yield Leak(HIDDEN, path, "what a camera or a program wrote about it")
        elif any(in_text(inside.decode("latin-1"), path)):
            yield Leak(HIDDEN, path, "a text with an address, a folder or a name")


def bare(data):
    """The same picture without them, point for point"""
    parts = parts_of(data)
    if not parts or not any(hidden for *_, hidden in parts):
        return data
    out = data[:parts[0][1]] + b"".join(data[start:end] for _, start, end, hidden in parts if not hidden)
    if data[:4] == b"RIFF":
        out = out[:4] + (len(out) - 8).to_bytes(4, "little") + out[8:]
        if out[12:16] == b"VP8X":  # it says which parts there are
            out = out[:20] + bytes([out[20] & ~0x0C]) + out[21:]
    return out


# ---- what git has ----
def in_file(path, data):
    """Everything in one file, and its name"""
    if NEVER.looks.search(path) and not meant(path, "the file itself"):
        yield Leak(NEVER, path, "")
    yield from in_text(path, path, lambda at: f"the name of {path}")
    if path.lower().endswith(PICTURES):
        yield from in_picture(data, path)
    elif not path.lower().endswith(BINARY):
        yield from in_text(data.decode("utf-8", "replace"), path)
    if path.lower().endswith((".ncs", ".exe", ".dll")) and (words := own_words()) and words.search(data.decode("latin-1")):
        yield Leak(OWN, path, "")


def blobs(rows):
    """[(path, bytes)] of [(id, path)]"""
    every, at = git("cat-file", "--batch", given="".join(f"{id}\n" for id, _ in rows).encode()), 0
    for _, path in rows:
        begin = every.index(b"\n", at) + 1
        size = int(every[at:begin].split()[-1])
        yield path, every[begin:begin + size]
        at = begin + size + 1  # not the rest as a new text each time: with 2258 files that was 100 of the 114 seconds


def in_commit(commit):
    """Every file of a commit"""
    rows = [(line.split()[2], line.split("\t", 1)[1]) for line in git("ls-tree", "-r", "-z", commit).decode().split("\0") if line and line.split()[1] == "blob"]
    for path, data in blobs(rows):
        yield from in_file(path, data)
    for path in git("ls-files", "-z", "-ci", "--exclude-standard").decode().split("\0"):
        if path and not meant(path, "the file itself"):
            yield Leak(IGNORED, path, "")


def in_changes(span):
    """Every line that came in with these commits, every picture and every name of a file, what they say, and who made them"""
    mine = own_addresses()
    marks = git("log", "--format=%x01%h%x02%ae%x02%ce%x02%B%x02", "--cc", "-U0", "--no-color", "--no-ext-diff", "--no-textconv", *span).decode("utf-8", "replace")
    for entry in marks.split("\x01")[1:]:
        commit, author, committer, message, changes = entry.split("\x02", 4)
        for address in {author, committer}:
            if (hit := KINDS[KIND_OF_MAIL].looks.fullmatch(address)) and mail(hit) and not meant("commits", address):
                yield Leak(AUTHOR if address.lower() in mine else THEIRS, commit, hint(address))
        yield from in_text(message, f"commits/{commit}", lambda at, commit=commit: f"the message of {commit}")
        for part in re.split(r"^diff --(?:git|cc) ", changes, flags=re.M)[1:]:
            path = re.search(r"^\+\+\+ (?:b/)?(.+?)\s*$", part, re.M)
            if not path or path[1] == "/dev/null":
                continue
            added = "\n".join(line.lstrip("+") for line in part.split("\n") if line.startswith("+") and not line.startswith("+++ "))
            yield from in_text(added, path[1], lambda at, commit=commit, path=path[1]: f"{path} in {commit}")
    rows = [line.split(" ", 1) for line in git("rev-list", "--objects", *span).decode("utf-8", "replace").splitlines() if " " in line]
    names = [(id, path) for id, path in rows if path.lower().endswith(PICTURES) or NEVER.looks.search(path)]
    for path, data in blobs(names):
        yield from in_file(path, data if path.lower().endswith(PICTURES) else b"")


KIND_OF_MAIL = next(n for n, kind in enumerate(KINDS) if kind.name == "e-mail address")


def since(base):
    """The commit to compare with, or None. A branch that is new has none (only zeros), and one that was replaced by force is unknown: then what the main branch has counts"""
    for name in (base, "origin/main", "main"):
        if name.strip("0") and not subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{name}^{{commit}}"], capture_output=True).returncode:
            return git("merge-base", name, "HEAD").decode().strip()
    return None


def told(leaks, say=print):
    """Says what was found, each kind with what helps -> was there nothing that counts?"""
    kinds = {}
    for leak in leaks:
        rows = kinds.setdefault(leak.kind.name, (leak.kind, {}))[1]
        rows.setdefault(f"{leak.where}{f': {leak.hint}' if leak.hint else ''}")
    for name, (kind, rows) in kinds.items():
        say(f"{'SECRET SCAN' if kind.counts else 'Only so that you know'}, {name}:", *[*rows][:12], *([f"and {len(rows) - 12} more"] if len(rows) > 12 else []), f"=> {kind.helps}.", sep="\n  ")
    if bad := any(kind.counts for kind, _ in kinds.values()):
        say("leaks.py fix mends what a program can mend. Is one of them meant to be public? A line in workflow_harness/public_on_purpose.txt says what and why.")
    else:
        say("Secret scan: nothing found that shouldn't get out")
    return not bad


# ---- mending ----
def mended(path, text):
    """The text with harmless words in place of what a program can replace"""
    for kind in KINDS:
        if kind.instead and not OTHERS.search(path):
            text = kind.looks.sub(lambda hit, kind=kind: kind.instead if (not kind.fits or kind.fits(hit)) and not meant(path, hit[0]) else hit[0], text)
        elif kind.fits is person:
            text = kind.looks.sub(lambda hit: hit[0][:-len(hit[1] or hit[2])] + "you" if person(hit) and not meant(path, hit[0]) else hit[0], text)
    return text


def fix(say=print):
    changed = []
    for path in filter(None, git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode().split("\0")):
        file = ROOT / path
        if not file.is_file():
            continue
        data = file.read_bytes()
        if NEVER.looks.search(path) and not meant(path, "the file itself"):
            git("rm", "--cached", "-q", "--ignore-unmatch", "--", path)
            ignored = ROOT / ".gitignore"
            ignored.write_text(ignored.read_text("utf-8").rstrip("\n") + f"\n/{path}\n" if ignored.is_file() else f"/{path}\n", "utf-8", newline="\n")
            changed.append(f"{path} is no longer in git, and .gitignore names it. It still lies on the disk")
        elif path.lower().endswith(PICTURES):
            if any(in_picture(data, path)) and (new := bare(data)) != data:
                file.write_bytes(new)
                changed.append(f"{path} lost its hidden data")
        elif not path.lower().endswith(BINARY) and not OTHERS.search(path):
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                continue
            if (new := mended(path, text)) != text:
                file.write_bytes(new.encode("utf-8"))
                changed.append(f"{path} has harmless words now")
    say(*(changed or ["Nothing here that a program can mend"]), sep="\n")
    left = [leak for path in filter(None, git("ls-files", "-z").decode().split("\0")) if (ROOT / path).is_file() for leak in in_file(path, (ROOT / path).read_bytes())]
    return told(left, say)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("check", "look", "history", "fix"))
    parser.add_argument("files", nargs="*")
    parser.add_argument("--base", default="", help="the commit to compare with. Otherwise the main branch")
    args = parser.parse_args()
    if args.what == "fix":
        return 0 if fix() else 1
    if args.what == "look":
        return 0 if told(leak for name in args.files for leak in in_file(Path(name).as_posix(), Path(name).read_bytes())) else 1
    base = since(args.base)
    span = [f"{base}..HEAD"] if args.what == "check" and base else ["HEAD"]
    return 0 if told([*in_commit("HEAD"), *in_changes(span)]) else 1


if __name__ == "__main__":
    sys.exit(main())
