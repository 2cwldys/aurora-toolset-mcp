"""The wiki of the project on GitHub: it is made from the docs, the guides, the study pages and the patch notes (docs/make_wiki.py), so it can say nothing else than they do.

    publish         from a commit that is on main. harness.py does it by itself once main is green, and looks whether everybody sees it on the front page
    compare         python workflow_harness/wiki.py compare [FOLDER]: is each page and each picture there as the docs make it? The job "Wiki" on GitHub asks that after each change of the wiki, also by hand
    follow          the same as publish, in a job on GitHub: after a merge with the button there nobody's own harness does it

The wiki is a git repository of its own beside the project's, and whoever may push here may push there. What somebody changed by hand on the wiki itself is never lost: it goes into the new pages, and both
say so until it stands in the docs. Needs only Python and git."""
import argparse
import base64
import contextlib
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "docs")]
from run_page import clean, write  # noqa: E402  (beside this file)

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
OURS = re.compile(r"(?:Up to update|Updates?) \d+\b")  # so begins what publish() writes over its commits. All others are by hand
LINES = 60  # of one page that are shown
BOT = "github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com"  # who commits in a job of GitHub


def newest(folder):
    """The number of the newest update among the pages of a wiki, or 0"""
    return max((int(path.stem.rpartition("-")[2]) for path in Path(folder).glob("Update-*.md")), default=0)


def address(url):
    """Where the wiki of a project is kept"""
    return re.sub(r"(?:\.git)?/?$", ".wiki.git", url, count=1)


def made(source, out):
    """Writes the pages as the docs of that copy have them -> "" or what went wrong"""
    done = subprocess.run([sys.executable, "-X", "utf8", str(Path(source) / "docs" / "make_wiki.py"), "--out", str(out), "--clean"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    return (done.stdout + done.stderr).strip()[-300:] if done.returncode else ""


def git(*args, folder=None):
    return subprocess.run(["git", "-C", str(folder or ROOT), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW).stdout.strip()


# ---- by hand ------------------------------------------------------------------
class ByHand(NamedTuple):
    since: str   # the commit that was published last
    who: list    # [(author, day, words)] of each commit since then, the newest first


def by_hand(pages, git):
    """What people changed on the wiki itself since it was published last, or None"""
    look = lambda: [line.split("\t", 3) for line in git("log", "--first-parent", "--format=%H%x09%an%x09%as%x09%s", folder=pages).splitlines()]
    rows = look()
    if OURS.match(rows[0][3]):
        return None
    if git("rev-parse", "--is-shallow-repository", folder=pages) == "true":  # all the history, only when it is needed
        git("fetch", "-q", "--unshallow", folder=pages)
        rows = look()
    if not (last := next((commit for commit, _, _, words in rows if OURS.match(words)), "")):
        return None
    who = [tuple(line.split("\t", 2)) for line in git("log", "--no-merges", "--format=%an%x09%as%x09%s", f"{last}..HEAD", folder=pages).splitlines()]
    return ByHand(last, [one for one in who if not OURS.match(one[2])]) if named(last, "HEAD", pages, git) else None


def named(one, other, pages, git):
    """The files that are different in two commits"""
    return [name for name in git("diff", "--name-only", "--no-renames", "-z", one, other, folder=pages).split("\0") if name]


def told(hand, kept, lost):
    """Which pages people changed themselves, and what to do with it. Nothing once all of it stands in the docs"""
    if not kept and not lost:
        return ""
    who = ", ".join(dict.fromkeys(f"{name} on {day}: {words!r}" for name, day, words in hand.who))
    pages = lambda names: ", ".join(Path(name).stem for name in names)
    return (f"\nSomebody changed the wiki itself since the last update ({who}). " + f"That is still there: {pages(kept)}. " * bool(kept)
            + f"The docs now say something else at the same place, so what was written by hand is only in the history of the page: {pages(lost)}. " * bool(lost)
            + 'Put it into the docs; until then the job "Wiki" is red. python workflow_harness/wiki.py compare shows it.')


# ---- making it anew ---------------------------------------------------------------
def publish(project, source, git):
    """-> what to say. project: the folder whose origin and name for commits count, source: a copy of the commit, git: harness.git"""
    url = git("remote", "get-url", "origin", folder=project)
    name, mail = (git("config", f"user.{one}", folder=project) for one in ("name", "email"))
    if not mail.endswith("@users.noreply.github.com"):  # a fresh copy would take the one of this computer, and everybody could read it for good
        return f"The wiki was not published: the commits of this project have the address {mail.partition('@')[0][:2]}...@{mail.partition('@')[2]}. Set git config user.email to the noreply address of GitHub"
    folder = Path(tempfile.mkdtemp(prefix="aurora_wiki_"))
    pages, more = folder / "pages", ""
    try:
        git("clone", "-q", "--depth", "1", "-c", "core.autocrlf=false", "-c", f"user.name={name}", "-c", f"user.email={mail}", address(url), str(pages), folder=folder)
        before, there, hand = newest(pages), git("rev-parse", "HEAD", folder=pages), by_hand(pages, git)
        if hand:
            git("reset", "-q", "--hard", hand.since, folder=pages)  # the new pages follow the last ones that were made, and what was done by hand comes on top
        git("rm", "-rqf", "--ignore-unmatch", ".", folder=pages)
        if wrong := made(source, pages):
            return f"The wiki was not published, for it can't be made: {wrong}"
        git("add", "-A", folder=pages)
        now = newest(pages)
        if git("status", "--porcelain", folder=pages) or hand:
            git("commit", "-q", "--allow-empty", "-m", f"Up to update {now}" if now == before else f"Update{f's {before + 1} to' if now > before + 1 else ''} {now}", folder=pages)
        if hand:
            new = git("rev-parse", "HEAD", folder=pages)
            lost = carried(pages, there, git)
            more = told(hand, named(new, "HEAD", pages, git), lost)
        many = len(named(there, "HEAD", pages, git))
        if not many:
            return f"Nothing new for the wiki.{more}" if more else "The wiki is as the docs are."
        git("push", "-q", "origin", "HEAD", folder=pages)
        return f"The wiki is up to date: update {now}, {many} files changed.{shown(url, now)}{more}"
    except subprocess.CalledProcessError as err:
        return f"The wiki was not published: {(err.stderr or '').strip()[-300:]}. \"harness.py wiki\" tries it again. A wiki that has no page yet needs its first one by hand, on its tab on GitHub"
    finally:
        shutil.rmtree(folder, onexc=freed)


def follow():
    """In a job of GitHub, once every job of main is green: the wiki follows main, whoever brought it there. Where somebody's own harness was first, nothing is left to do. It takes main itself and never what
    a pull request brings, for it may write -> whether it went wrong"""
    looked_at = os.environ.get("LOOKED_AT", "")  # the commit whose jobs are green
    if looked_at and git("rev-parse", "HEAD") != looked_at:
        print("main has gone on since then. The wiki follows when the jobs of its newest commit are green.")
        return False
    with known_as(*BOT, os.environ.get("GITHUB_TOKEN", "")):
        said = publish(ROOT, ROOT, git)
    write(f"## {said.strip()}\n")
    print(said)
    return "was not published" in said


@contextlib.contextmanager
def known_as(name, mail, token=""):
    """Meanwhile git knows who commits, and who may push. It hears that from the environment, so nothing of it is written down or stands in a command line"""
    says = {"user.name": name, "user.email": mail, **({"http.https://github.com/.extraheader": f"AUTHORIZATION: basic {base64.b64encode(f'x-access-token:{token}'.encode()).decode()}"} if token else {})}
    more = {"GIT_CONFIG_COUNT": str(len(says))}
    for n, (key, value) in enumerate(says.items()):
        more |= {f"GIT_CONFIG_KEY_{n}": key, f"GIT_CONFIG_VALUE_{n}": value}
    before = {key: os.environ.get(key) for key in more}
    os.environ.update(more)
    try:
        yield
    finally:
        for key, was in before.items():
            if was is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = was


def carried(pages, theirs, git):
    """Takes what people changed themselves over into the new pages -> the pages where the docs say something else at the same place now, so that theirs couldn't stay"""
    says = "With what was changed by hand"
    try:
        git("merge", "-q", "--no-ff", "-m", says, theirs, folder=pages)
        return []
    except subprocess.CalledProcessError:
        lost = [name for name in git("diff", "--name-only", "--diff-filter=U", "-z", folder=pages).split("\0") if name]
        git("merge", "--abort", folder=pages)
    try:
        git("merge", "-q", "--no-ff", "-X", "ours", "-m", says, theirs, folder=pages)
    except subprocess.CalledProcessError:  # a page that is gone
        git("merge", "--abort", folder=pages)
        git("merge", "-q", "--no-ff", "-s", "ours", "-m", "What was changed by hand is in the history", theirs, folder=pages)
    return lost


def shown(url, number, seconds=60):
    """Whether the front page has that update for everybody. A push is not yet a page: only what is seen there may be called online"""
    page = f"{re.sub(r'(?:[.]git)?/?$', '', url, count=1)}/wiki"
    if not page.startswith("https://"):
        return ""
    end = time.monotonic() + seconds
    while True:
        try:
            with urllib.request.urlopen(urllib.request.Request(page, headers={"User-Agent": "workflow-harness", "Cache-Control": "no-cache"}), timeout=20) as answer:
                if f"Update-{number:04}" in answer.read().decode("utf-8", "replace"):
                    return f" It is online: {page} shows update {number}."
        except OSError:
            pass
        if time.monotonic() > end:
            return f" But {page} doesn't show update {number} yet. Look there before you tell anybody that it is online."
        time.sleep(5)


# ---- the same as the docs? -------------------------------------------------------------
class Apart(NamedTuple):
    name: str     # Home.md
    what: str     # what is wrong with it
    lines: list   # of a page: what it says instead, as a difference


def files(folder):
    """{name: content} of all that a wiki consists of. The ends of the lines are not what is asked"""
    out = {}
    for path in sorted(Path(folder).rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.is_file() and name.partition("/")[0] != ".git":
            said = path.read_bytes()
            out[name] = said.replace(b"\r\n", b"\n") if path.suffix in (".md", ".svg") else said
    return out


def compared(there, wanted):
    """-> [Apart], for {name: content} of the wiki and of what the docs make"""
    out = []
    for name in sorted({*there, *wanted}):
        if name not in there:
            out.append(Apart(name, "is missing in the wiki", []))
        elif name not in wanted:
            out.append(Apart(name, "is only in the wiki. The docs know nothing of it", []))
        elif there[name] != wanted[name]:
            lines = [*difflib.unified_diff(*(text.decode("utf-8", "replace").split("\n") for text in (wanted[name], there[name])), "the docs", "the wiki", n=1, lineterm="")] if name.endswith(".md") else []
            out.append(Apart(name, "says something else" if lines else "is another picture", lines))
    return out


def report(apart, there, wanted, sources, owed, all_of_them):
    """The page of the job on GitHub, in Markdown. sources: {page: the file to change it in}"""
    many = lambda some, kind: sum(name.endswith(".md") == kind for name in some)
    newest_of = lambda some: max((int(name[7:-3]) for name in some if re.fullmatch(r"Update-\d+\.md", name)), default=0)
    out = ["## The wiki says what the docs say" if not apart else f"## {len(apart)} files of the wiki are not as the docs make them", "", "| | In the wiki | In the docs |", "|---|---|---|",
           f"| Newest update | {newest_of(there)} | {newest_of(wanted)} |", f"| Pages | {many(there, True)} | {many(wanted, True)} |", f"| Pictures | {many(there, False)} | {many(wanted, False)} |", ""]
    if newest_of(there) < newest_of(wanted):
        out += ["The wiki is behind: the harness publishes it as soon as every job of main is green. By hand: `runtime\\python.exe workflow_harness\\harness.py wiki`.", ""]
    elif apart:
        out += ["Somebody changed the wiki itself. That is not lost with the next update, but it belongs into the docs: put it into the file named here, or take it back in the history of the page.", ""]
    for one in apart[:40]:
        source = sources.get(Path(one.name).stem, "") if one.lines else ""
        out.append(f"- **{clean(Path(one.name).stem if one.name.endswith('.md') else one.name)}** {one.what}{f'. It is made from `{source}`' if source else ''}")
        if one.lines:
            some = "\n".join(f"  {line}".replace("```", "'''") for line in one.lines[:LINES])
            out += ["", "  <details><summary>What is different</summary>", "", f"  ```diff\n{some}\n  ```", *([f"  and {len(one.lines) - LINES} lines more"] if len(one.lines) > LINES else []), "  </details>", ""]
    if len(apart) > 40:
        out.append(f"- and {len(apart) - 40} more")
    out += ["", f"**{all_of_them - len(owed)} of {all_of_them}** guides and tools are explained on a page of their own, with pictures and examples. The others have what the agents read, and wait for theirs."]
    return "\n".join(out) + "\n"


def compare(there=None):
    """-> whether something is different. Says it, and writes it onto the page of the job"""
    import make_wiki
    study = make_wiki.study
    with tempfile.TemporaryDirectory(prefix="aurora_wiki_", ignore_cleanup_errors=True) as folder:
        if not there:
            there = Path(folder) / "there"
            subprocess.run(["git", "-c", "core.autocrlf=false", "clone", "-q", "--depth", "1", address(make_wiki.repository()), str(there)], check=True, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        if wrong := made(ROOT, Path(folder) / "wanted"):
            print(f"The pages can't be made: {wrong}")
            return True
        now, wanted = files(there), files(Path(folder) / "wanted")
    apart = compared(now, wanted)
    page = report(apart, now, wanted, {name: path.relative_to(ROOT).as_posix() for name, path in make_wiki.written_in().items()}, study.owed(), len(study.topics()) + len(study.tools()))
    write(page)
    print(page)
    return bool(apart)


def freed(remove, path, _):
    """What git writes can't be deleted on Windows before it is allowed"""
    try:
        Path(path).chmod(0o700)
        remove(path)
    except OSError:
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("compare", "follow"))
    parser.add_argument("folder", nargs="?", type=Path, help="for compare: a copy of the wiki that is here already")
    args = parser.parse_args()
    return follow() if args.do == "follow" else compare(args.folder)


if __name__ == "__main__":
    sys.exit(int(main()))
