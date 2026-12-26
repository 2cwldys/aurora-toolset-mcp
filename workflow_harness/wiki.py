"""The wiki of the project on GitHub, made anew from a commit: its pages come from the docs, the guides and the patch notes (docs/make_wiki.py). harness.py does it once main is green, so the wiki is never behind.
It is a git repository of its own beside the project's, and whoever may push here may push there"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def newest(folder):
    """The number of the newest update among the pages of a wiki, or 0"""
    return max((int(path.stem.rpartition("-")[2]) for path in Path(folder).glob("Update-*.md")), default=0)


def publish(project, source, git):
    """-> what to say. project: the folder whose origin and name for commits count, source: a copy of the commit, git: harness.git"""
    url = re.sub(r"(?:\.git)?/?$", ".wiki.git", git("remote", "get-url", "origin", folder=project), count=1)
    name, mail = (git("config", f"user.{one}", folder=project) for one in ("name", "email"))
    if not mail.endswith("@users.noreply.github.com"):  # a fresh copy would take the one of this computer, and everybody could read it for good
        return f"The wiki was not published: the commits of this project have the address {mail.partition('@')[0][:2]}...@{mail.partition('@')[2]}. Set git config user.email to the noreply address of GitHub"
    folder = Path(tempfile.mkdtemp(prefix="aurora_wiki_"))
    pages = folder / "pages"
    try:
        git("-c", "core.autocrlf=false", "clone", "-q", "--depth", "1", url, str(pages), folder=folder)
        before = newest(pages)
        done = subprocess.run([sys.executable, "-X", "utf8", str(Path(source) / "docs" / "make_wiki.py"), "--out", str(pages), "--clean"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if done.returncode:
            return f"The wiki was not published, for it can't be made: {(done.stdout + done.stderr).strip()[-300:]}"
        for key, value in {"core.autocrlf": "false", "user.name": name, "user.email": mail}.items():
            git("config", key, value, folder=pages)
        git("add", "-A", folder=pages)
        many = len(git("status", "--porcelain", "--no-renames", folder=pages).splitlines())
        if not many:
            return "The wiki is as the docs are."
        now = newest(pages)
        git("commit", "-q", "-m", f"Up to update {now}" if now == before else f"Update{f's {before + 1} to' if now > before + 1 else ''} {now}", folder=pages)
        git("push", "-q", "origin", "HEAD", folder=pages)
        return f"The wiki is up to date: update {now}, {many} files changed."
    except subprocess.CalledProcessError as err:
        return f"The wiki was not published: {(err.stderr or '').strip()[-300:]}. \"harness.py wiki\" tries it again. A wiki that has no page yet needs its first one by hand, on its tab on GitHub"
    finally:
        shutil.rmtree(folder, onexc=freed)


def freed(remove, path, _):
    """What git writes can't be deleted on Windows before it is allowed"""
    try:
        Path(path).chmod(0o700)
        remove(path)
    except OSError:
        pass
