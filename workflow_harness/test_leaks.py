"""Tests of the secret scan. Everything secret here is made up, and put together only when the test runs: written out it would be found, here and by GitHub"""
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leaks  # noqa: E402

CHANCE = "9fK2xQ7vLm4TzR8wYb3NcJ6hDp5GsA1eUq0i"  # 36 characters
KEYS = {"key of GitHub": "gh" + "p_" + CHANCE, "key of an AI service": "sk" + "-ant-" + CHANCE, "key of Hugging Face": "h" + "f_" + CHANCE.replace("9", "a"), "key of AWS": "AK" + "IA" + "Q7VLM4TZR8WYB3NC",
        "key of Google": "AI" + "za" + CHANCE[:35], "key of a package index": "np" + "m_" + CHANCE, "key of Telegram": "123456789" + ":AA" + CHANCE[:33],
        "private key": "-----BEGIN " + "OPENSSH PRIVATE KEY-----", "address with a password": "https://ann:" + "h7Kq2mZ" + "@git.somewhere.net/x", "password": "api_key = '" + CHANCE[:20] + "'"}
REAL_WORDS = leaks.own_words.__wrapped__
MAIL, FOLDER = "ann.smith" + "@" + "somewhere.net", "C:" + "\\Users\\" + "ann"


def png(*parts):
    """A picture of 1 x 1 points with such parts in it: [(name, bytes)]"""
    from PIL import Image
    out = io.BytesIO()
    Image.new("RGB", (1, 1), (9, 8, 7)).save(out, "PNG")
    data = out.getvalue()
    return data[:33] + b"".join(len(inside).to_bytes(4, "big") + name + inside + b"\0\0\0\0" for name, inside in parts) + data[33:]


class Tests(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(leaks, "own_words", lambda: None))

    def kinds(self, text, path="a.py"):
        return [leak.kind.name for leak in leaks.in_text(text, path)]

    def test_each_kind_of_key(self):
        for name, key in KEYS.items():
            self.assertIn(name, self.kinds(f"x = 1\nkey: {key}\n"), name)
            for leak in leaks.in_text(key, "a.py"):
                self.assertNotIn(CHANCE[:8], leak.hint)  # the answer stands in a public log
        self.assertEqual(self.kinds(KEYS["key of GitHub"], "vendor/x/readme.txt"), ["key of GitHub"])  # also in the work of others

    def test_what_only_looks_like_one(self):
        for text in ('password = "your-password-here"', 'token = "tokenizer_config"', "https://user:password@example.com/x", "https://a:b@freesound.org/x", "sk-learn-is-a-library-for-python-and-more", "three@0.188.0",
                     "git@github.com:a/b.git", "13092937+x@users.noreply.github.com", "you@example.com", "version 1.79.8193.37", "Pillow==11.3.0.1", "127.0.0.1:8080", "0.0.0.0", "192.0.2.17", "255.255.255.0",
                     "C:\\Users\\you\\x", "C:/Users/%USERNAME%/x", "/home/<name>/x", "/home/runner/work", r"/home/\\S+ is outside", "at 10:20:30:40", "00:00:00:00:00:00", "00:00:5E:00:53:01", "home/kitchen",
                     r'"class A:\n@unittest.skip()"'):
            self.assertEqual(self.kinds(text), [], text)
        self.assertEqual(self.kinds("\\n" + MAIL), ["e-mail address"])  # a line may well begin with one

    def test_addresses_and_folders(self):
        for text, kind in ((MAIL, "e-mail address"), (f"mailto:{MAIL}", "e-mail address"), ("server 81.2." + "69.142", "network address"), ("http://192.168." + "1.23/x", "network address"),
                           ("2a02:810d:4b" + "3f:1c00:9d2:77ab:41c:e1f0", "network address"), ("d8:3a:dd:" + "1f:22:9c", "address of a network card"), (FOLDER + "\\notes", "folder with somebody's name"),
                           (FOLDER.replace("\\", "\\\\"), "folder with somebody's name"), ("/ho" + "me/ann/x", "folder with somebody's name"), ("/mnt/c/Us" + "ers/ann/x", "folder with somebody's name"),
                           ("C--Us" + "ers-ann", "folder with somebody's name")):
            self.assertEqual(self.kinds(text), [kind], text)
        self.assertEqual(self.kinds(MAIL, "vendor/x/LICENSE"), [])  # authors who published it themselves

    def test_the_place_is_told(self):
        self.assertEqual([leak.where for leak in leaks.in_text(f"a\nb\n{MAIL}", "docs/a.md")], ["docs/a.md:3"])
        said = []
        self.assertFalse(leaks.told(leaks.in_text(f"{MAIL}\n{FOLDER}", "a.md"), lambda *lines, sep="": said.append(sep.join(lines))))
        self.assertIn("SECRET SCAN, e-mail address:\n  a.md:1: ann... (23 characters)\n  => ", said[0])
        self.assertIn("a.md:2: (3 characters)", said[1])  # a short name would stand there whole
        self.assertTrue(leaks.told([], said.append))

    def test_own_words(self):
        with mock.patch.object(leaks, "own_words", lambda: leaks.re.compile("moonbase", leaks.re.I)):
            self.assertEqual(self.kinds("The MoonBase server"), [leaks.OWN.name])
            self.assertEqual([leak.hint for leak in leaks.in_text("moonbase", "a.md")], [""])  # not even hinted at

    def test_the_names_of_this_computer(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(leaks, "git", lambda *args: folder.encode()):
            Path(folder, "private_words.txt").write_text("# mine\n\nmoonbase\n", "utf-8")
            with mock.patch.dict(os.environ, {"USERNAME": "annsmith", "COMPUTERNAME": "runner", "GITHUB_ACTIONS": ""}):
                self.assertTrue(REAL_WORDS().search("made by AnnSmith"))
                self.assertTrue(REAL_WORDS().search("the Moonbase"))
                self.assertFalse(REAL_WORDS().search("a runner, mine"))  # a name that everybody has
            with mock.patch.dict(os.environ, {"USERNAME": "annsmith", "GITHUB_ACTIONS": "true"}):
                self.assertIsNone(REAL_WORDS())

    def test_files_that_never_belong_here(self):
        for path in (".env", "a/.env.local", "id_ed25519", "x/server.pem", "credentials.json", ".claude/settings.local.json", "log/talk.jsonl", "my.mod", "things.hak", "a.log"):
            self.assertEqual([leak.kind.name for leak in leaks.in_file(path, b"")], [leaks.NEVER.name], path)
        for path in (".env.example", "aurora_mcp/log.py", "docs/module.md", "model.py"):
            self.assertEqual([*leaks.in_file(path, b"")], [], path)

    def test_pictures_carry_nothing_hidden(self):
        clean, tells = png(), png((b"tEXt", b"Comment\0" + FOLDER.encode()), (b"tEXt", b"Software\0Painter 3"))
        self.assertEqual([*leaks.in_file("a.png", clean)], [])
        self.assertEqual([*leaks.in_file("a.png", png((b"tEXt", b"Software\0Painter 3")))], [])  # that harms nobody
        self.assertEqual([leak.kind.name for leak in leaks.in_file("a.png", tells)], [leaks.HIDDEN.name])
        self.assertEqual(leaks.bare(tells), clean)
        photo = b"\xff\xd8\xff\xe1\x00\x10Exif\0\0MM\0*\0\0\0\0\xff\xdb\x00\x04ab\xff\xda\x00\x02points\xff\xd9"
        self.assertEqual([leak.kind.name for leak in leaks.in_file("a.jpg", photo)], [leaks.HIDDEN.name])
        self.assertEqual(leaks.bare(photo), b"\xff\xd8\xff\xdb\x00\x04ab\xff\xda\x00\x02points\xff\xd9")
        part = lambda name, inside: name + len(inside).to_bytes(4, "little") + inside + b"\0" * (len(inside) % 2)
        whole = lambda *parts: b"RIFF" + (4 + len(b"".join(parts))).to_bytes(4, "little") + b"WEBP" + b"".join(parts)
        web = whole(part(b"VP8X", bytes([0x18]) + bytes(9)), part(b"VP8L", b"abc"), part(b"EXIF", b"MM\0*"))
        self.assertEqual([leak.kind.name for leak in leaks.in_file("a.webp", web)], [leaks.HIDDEN.name])
        self.assertEqual(leaks.bare(web), whole(part(b"VP8X", bytes([0x10]) + bytes(9)), part(b"VP8L", b"abc")))

    def test_words_are_mended(self):
        self.assertEqual(leaks.mended("a.md", f"{FOLDER}\\x, {MAIL}, 81.2." + "69.142, 127.0.0.1"), "C:\\Users\\you\\x, you@example.com, 192.0.2.1, 127.0.0.1")
        self.assertEqual(self.kinds(leaks.mended("a.md", f"{FOLDER}\\x, {MAIL}")), [])

    def test_a_reason_lets_it_through(self):
        with mock.patch.object(leaks, "on_purpose", lambda: {("docs/a.md", MAIL), ("docs/b*", MAIL)}):
            self.assertEqual([self.kinds(MAIL, path) for path in ("docs/a.md", "docs/big.md", "docs/c.md", leaks.PUBLIC)], [[], [], ["e-mail address"], []])
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(leaks, "HERE", Path(folder)):
            Path(folder, "public_on_purpose.txt").write_text(f"{MAIL}\n", "utf-8")
            with self.assertRaisesRegex(SystemExit, "reason is missing"):
                leaks.on_purpose.__wrapped__()

    def test_the_sign_off_of_dependabot(self):
        """It is in each of its commits, and turned its pull request red. In a file it is still an address, and so is any other in a message"""
        address = "support" + "@" + "github.com"
        self.assertEqual(self.kinds(f"Bump x\n\nSigned-off-by: dependabot[bot] <{address}>", "commits/d84203e3"), [])
        self.assertEqual(self.kinds(address, "docs/a.md"), ["e-mail address"])
        self.assertEqual(self.kinds(MAIL, "commits/d84203e3"), ["e-mail address"])

    def test_the_files_of_git_are_read_once(self):
        """What was left of all of them was copied again for each file: two minutes before each push, and nobody knew why"""
        files = [("a.md", b"one\ntwo\n"), ("empty.md", b""), ("b.png", bytes(range(256)))]
        asked = []

        class Said(bytes):
            def __getitem__(self, at):
                asked.append(at)
                return super().__getitem__(at)
        said = Said(b"".join(b"%d blob %d\n%s\n" % (n, len(data), data) for n, (_, data) in enumerate(files)))
        with mock.patch.object(leaks, "git", lambda *_, given: said):
            self.assertEqual([*leaks.blobs([(str(n), path) for n, (path, _) in enumerate(files)])], files)
        self.assertLess(sum(at.stop - at.start for at in asked), len(said) + 1)

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_a_real_history(self):
        """What was taken out again is found all the same, and so is the address of who made a commit"""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, mock.patch.object(leaks, "ROOT", Path(folder)):
            def git(*args, mailbox="1+t@users.noreply.github.com"):
                return subprocess.run(["git", "-C", folder, "-c", "user.name=T", "-c", f"user.email={mailbox}", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
                                      check=True, capture_output=True, text=True).stdout.strip()

            def commit(message, text, **more):
                Path(folder, "a.md").write_text(text, "utf-8", newline="\n")
                git("add", "-A"), git("commit", "-qm", message, **more)

            def found(what="check"):
                with mock.patch.object(sys, "argv", ["leaks.py", what, "--base", "main"]), contextlib.redirect_stdout(io.StringIO()) as said:
                    return leaks.main(), said.getvalue()
            git("init", "-q", "-b", "main")
            commit("Start", "one\n")
            git("checkout", "-qb", "work")
            commit("More", "one\ntwo\n")
            self.assertEqual(found(), (0, "Secret scan: nothing found that shouldn't get out\n"))
            commit("Oops", f"one\n{MAIL}\n")
            commit("Out again", "one\n")
            red, text = found()
            self.assertEqual(red, 1)
            self.assertRegex(text, r"a\.md in \w{7}: ann\.\.\.")
            self.assertNotIn(MAIL, text)
            git("reset", "-q", "--hard", "HEAD~2")
            self.assertEqual(found()[0], 0)
            commit("Of a helper", "one\nthree\n", mailbox=MAIL)
            green, text = found()
            self.assertEqual(green, 0)  # theirs to decide, and nobody's pull request turns red for it
            self.assertIn(f"Only so that you know, {leaks.THEIRS.name}", text)
            git("config", "user.email", MAIL)
            red, text = found()
            self.assertEqual(red, 1)
            self.assertIn(f"SECRET SCAN, {leaks.AUTHOR.name}", text)
            git("reset", "-q", "--hard", "HEAD~1")
            commit(f"Thanks to {MAIL}", "one\nthree\n")
            self.assertRegex(found()[1], r"the message of \w{7}: ann")
            for one, red in ((git("log", "-1", "--format=%h"), 0), ("0000000", 1)):  # a reason counts for one message, and for no other
                with mock.patch.object(leaks, "on_purpose", lambda one=one: {(f"commits/{one}*", MAIL)}):
                    self.assertEqual(found()[0], red)
            git("reset", "-q", "--hard", "HEAD~1")
            Path(folder, ".gitignore").write_text("notes.txt\n", "utf-8")
            Path(folder, "notes.txt").write_text("mine", "utf-8")
            git("add", "-f", "notes.txt", ".gitignore"), git("commit", "-qm", "By force")
            self.assertIn(leaks.IGNORED.name, found()[1])
            self.assertEqual(found("history")[0], 1)

            Path(folder, "a.md").write_text(f"{FOLDER}\\x\n", "utf-8")
            Path(folder, "server.pem").write_text("x", "utf-8")
            git("rm", "-q", "--cached", "notes.txt"), git("add", "server.pem"), git("commit", "-qam", "To mend")
            with contextlib.redirect_stdout(io.StringIO()) as said:
                self.assertTrue(leaks.fix())
            self.assertIn("server.pem is no longer in git", said.getvalue())
            self.assertEqual(Path(folder, "a.md").read_text("utf-8"), "C:\\Users\\you\\x\n")
            self.assertTrue(Path(folder, "server.pem").is_file())  # only git lets go of it
            self.assertEqual(git("ls-files").split(), [".gitignore", "a.md"])
            self.assertIn("/server.pem", Path(folder, ".gitignore").read_text("utf-8"))


class Workflow(unittest.TestCase):
    """Its badge in the README says that nothing secret is in here. So it has to look at everything, and not at the newest commit alone"""

    def test_it_looks_at_all_that_was_ever_committed(self):
        text = (leaks.ROOT / ".github" / "workflows" / "security.yml").read_text("utf-8")
        self.assertIn("leaks.py history", text)
        self.assertEqual(text.count("actions/checkout@"), text.count("fetch-depth: 0"))  # without it GitHub fetches one commit
        self.assertIn("schedule:", text)
        self.assertRegex(text, r"(?m)^permissions:\n  contents: read$")
        self.assertNotIn(": write", text)
        for action in re.findall(r"uses: (\S+)", text):  # what others wrote is named by its commit
            self.assertRegex(action, r"^actions/|@[0-9a-f]{40}$")


if __name__ == "__main__":
    unittest.main()
