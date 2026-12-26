"""Tests of the painter: with a pretend GitHub, a pretend painter and a pretend language model. Nothing is downloaded, no window opens, and the graphics card has nothing to do"""
import contextlib
import hashlib
import io
import json
import shutil
import sys
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine
import pictures
import turns
from PIL import Image

NAME = "sd-cli.exe" if sys.platform == "win32" else "sd-cli"


def packed(inside=b"a program"):
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr(NAME, inside)
    return file.getvalue()


class Pretended(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="pictures_", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve() / "pictures"
        self.runs, self.color, self.slow = [], (90, 60, 30), {}
        for what in (mock.patch.object(pictures, "HOME", self.home), mock.patch.object(turns, "game", lambda: ""), mock.patch.object(engine, "address", lambda: ""), mock.patch.object(turns, "run", self.painted)):
            what.start()
            self.addCleanup(what.stop)

    def here(self, size="large", version="old"):
        """The painter is installed"""
        (self.home / "models").mkdir(parents=True, exist_ok=True)
        (self.home / "program").mkdir(exist_ok=True)
        (self.home / "program" / NAME).write_bytes(b"a program")
        for _, name, *_ in pictures.files(size).values():
            (self.home / "models" / name).write_bytes(b"x")
        pictures.noted(version=version)
        real = pictures.files
        small = mock.patch.object(pictures, "files", lambda size: {part: (site, name, 1, checksum) for part, (site, name, _, checksum) in real(size).items()})
        small.start()
        self.addCleanup(small.stop)

    def painted(self, command, who, timeout=0, folder=None, kind="", patience=0):
        """What the program would do: a picture with something on it, for each that it is asked for"""
        self.runs.append((command, kind))
        first = int(command[command.index("--output-begin-idx") + 1])
        for n in range(first, first + int(command[command.index("--batch-count") + 1])):
            picture = Image.new("RGB", (64, 64), self.color)
            if self.color != (0, 0, 0):
                picture.paste((230, 220, 200), (0, 0, 32, 64))
            picture.save(command[command.index("-o") + 1].replace("%d", str(n)))
        return mock.Mock(returncode=0, stdout="", stderr="")


class Painter(Pretended):
    def test_the_size_goes_by_the_graphics_card(self):
        self.assertEqual([pictures.advised(gb) for gb in (16, 12, 9.6, 8, 4, 3, 0)], ["large", "large", "large", "small", "small", "", ""])
        with mock.patch.object(engine, "cards", lambda: [("a card", 16.0)]):
            self.assertIn("7.2 GB in all", pictures.told("large"))
            self.assertIn("It suits your a card with 16 GB", pictures.told("large"))
        self.assertIn("5.3 GB in all", pictures.told("small"))

    def test_what_is_pinned_can_be_fetched_and_checked(self):
        """Each file has an address with a fixed revision, a size and a checksum: nobody can put something else into its place"""
        for size in pictures.PINNED["model"]["sizes"]:
            for site, name, large, checksum in pictures.files(size).values():
                self.assertRegex(site + name, r"^https://huggingface\.co/[\w.-]+/[\w.-]+/resolve/[0-9a-f]{40}/(?:[\w.-]+/)*[\w.-]+\.(?:gguf|safetensors)$")
                self.assertRegex(checksum, r"^[0-9a-f]{64}$")
                self.assertGreater(large, 10 ** 8)
        for system in ("win32", "linux"):
            with mock.patch.object(sys, "platform", system):
                site, name, large, checksum = pictures.release()
                self.assertRegex(site + name, r"^https://github\.com/leejet/stable-diffusion\.cpp/releases/download/[\w.-]+/[\w.-]+vulkan[\w.-]*\.zip$")
                self.assertRegex(checksum, r"^[0-9a-f]{64}$")
                self.assertIn(pictures.PINNED["program"]["version"].rsplit("-", 1)[1], name)

    def test_install_gets_what_is_missing_and_nothing_twice(self):
        got = []

        def download(name, size, checksum, site="", home=None, tells=None):
            got.append(name)
            path = home / "download" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(packed() if name.endswith(".zip") else b"x")
            return path
        with mock.patch.object(engine, "download", download), mock.patch.object(engine, "room", lambda needed, place: None), mock.patch.object(engine, "cards", lambda: [("a card", 8.0)]):
            pictures.install()
            self.assertEqual(got, [pictures.release()[1], *(name for _, name, *_ in pictures.files("small").values())])
            self.assertFalse((self.home / "download").exists())
            self.assertTrue(pictures.program())
            (self.home / "models" / pictures.files("small")["reader"][1]).unlink()
            pictures.install("small")
            self.assertEqual(got[4:], [pictures.files("small")["reader"][1]])
        with mock.patch.object(engine, "cards", lambda: []), self.assertRaisesRegex(engine.Problem, "at least 4 GB"):
            pictures.install()
        self.assertGreaterEqual(pictures.remove(), 0)
        self.assertFalse(self.home.exists())

    def test_nothing_is_fetched_or_deleted_without_a_yes(self):
        """The scripts install_pictures.cmd and .sh ask in their window. Each says first what it is about"""
        def run(answer, *given):
            asked, out, did = [], io.StringIO(), []
            with mock.patch.object(sys, "argv", ["pictures.py", *given]), mock.patch("builtins.input", lambda question: asked.append(question) or answer), contextlib.redirect_stdout(out), \
                    mock.patch.object(pictures, "card", lambda: ("a card", 16)), mock.patch.object(pictures, "install", lambda size: did.append(size)):
                return pictures.main(), len(asked), did, out.getvalue()
        code, asked, did, said = run("no", "--install")
        self.assertEqual((code, asked, did), (1, 1, []))
        self.assertRegex(said, r"This downloads .*7\.2 GB(?s:.*)Nothing was downloaded\.")
        self.assertEqual(run("yes", "--install")[:3], (0, 1, ["large"]))
        self.assertEqual(run("", "--install", "--yes", "--size", "small")[:3], (0, 0, ["small"]))
        self.here()
        self.assertEqual(run("", "--install")[:3], (0, 0, []))  # it is here already
        self.assertEqual((run("no", "--remove")[:2], self.home.exists()), ((1, 1), True))
        self.assertEqual((run("yes", "--remove")[:2], self.home.exists()), ((0, 1), False))
        self.assertEqual(run("", "--remove")[:2], (0, 0))  # nothing is there, so there is nothing to ask

    def test_the_scripts_give_on_what_they_are_given(self):
        """Without a word they install, and everything else goes to pictures.py as it is"""
        cmd, sh = ((Path(__file__).with_name(f"install_pictures.{kind}")).read_text("utf-8") for kind in ("cmd", "sh"))
        for text, plain in ((cmd, 'set "WHAT=--install"'), (sh, 'pictures --install "$@"')):
            self.assertIn(plain, text)
            for other in ("--newer", "--try", "--remove"):
                self.assertIn(other, text.split(plain, 1)[1] if text is cmd else text.split(plain, 1)[0])

    def test_it_paints_in_the_line_for_the_graphics_card(self):
        self.here()
        out = pictures.paint("a tavern sign with a raven", self.home / "out", many=3, like=["one.png", "two.png"], shape="wide", seed=5)
        self.assertEqual([file.name for file in out], ["picture_0.png", "picture_1.png", "picture_2.png"])
        [(command, kind)] = self.runs
        self.assertEqual(kind, turns.CARD)
        line = " ".join(command)
        for part in ("-p a tavern sign with a raven", "--steps 4", "-W 1216 -H 832", "--batch-count 3", "--seed 5", "--ref-image one.png --ref-image two.png", "--offload-to-cpu"):
            self.assertIn(part, line)
        old = out[0].read_bytes()
        self.color = (10, 90, 200)
        self.assertEqual([file.name for file in pictures.paint("another", self.home / "out", many=2)], ["picture_3.png", "picture_4.png"])  # only what is new comes back, and nothing is painted over
        self.assertEqual(out[0].read_bytes(), old)

    def test_nothing_is_painted_beside_a_game_or_without_the_painter(self):
        with self.assertRaisesRegex(pictures.NotThere, r"isn't here yet.*GB in all"):
            pictures.paint("a box", self.home / "out")
        self.here()
        with mock.patch.object(turns, "game", lambda: "Neverwinter Nights"), self.assertRaisesRegex(engine.Problem, "Neverwinter Nights is running"):
            pictures.paint("a box", self.home / "out")
        self.assertEqual(self.runs, [])

    def test_an_empty_picture_is_none(self):
        self.here()
        self.color = (0, 0, 0)
        self.assertEqual(pictures.paint("a box", self.home / "out"), [])
        self.assertEqual([*(self.home / "out").iterdir()], [])

    def test_a_painter_that_fails_says_why(self):
        self.here()
        with mock.patch.object(turns, "run", lambda *_, **__: mock.Mock(returncode=1, stdout="loading\n", stderr="[ERROR] out of memory\n")), self.assertRaisesRegex(engine.Problem, "out of memory"):
            pictures.paint("a box", self.home / "out")

    def test_the_language_model_leaves_the_card_first(self):
        asked = []

        class Ollama(BaseHTTPRequestHandler):
            def do_GET(self):
                self.answer({"models": [{"name": "qwen3.5:9b"}]})

            def do_POST(self):
                asked.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.answer({"done": True})

            def answer(self, what):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(what).encode())

            def log_message(self, *_):
                pass
        server = HTTPServer(("127.0.0.1", 0), Ollama)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with mock.patch.object(engine, "address", lambda: f"http://127.0.0.1:{server.server_port}"):
            self.assertEqual(pictures.language_model_rests(), ["qwen3.5:9b"])
        self.assertEqual(asked, [{"model": "qwen3.5:9b", "keep_alive": 0}])
        with mock.patch.object(engine, "address", lambda: "http://127.0.0.1:9"):
            self.assertEqual(pictures.language_model_rests(), [])  # it has just gone: then the card is free


class Newer(Pretended):
    """A newer program is tried beside the old one, and only takes its place if it paints as well"""
    def offered(self, version, data, name=None):
        """What GitHub would say, and what comes from it"""
        name = name or pictures.release()[1].replace("0a45f1e", "1b2c3d4")
        said = {"tag_name": version, "assets": [{"name": "sd-other-system.zip", "size": 1, "digest": "sha256:00"}, {"name": name, "size": len(data), "digest": f"sha256:{hashlib.sha256(data).hexdigest()}"}]}

        def download(name, size, checksum, site="", home=None, tells=None):
            self.assertIn(version, site)
            path = home / "download" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return path
        for what in (mock.patch("urllib.request.urlopen", lambda *_, **__: io.BytesIO(json.dumps(said).encode())), mock.patch.object(engine, "download", download)):
            what.start()
            self.addCleanup(what.stop)

    def test_it_changes_over_when_the_newer_one_paints(self):
        self.here()
        self.offered("master-1400-1b2c3d4", packed(b"a newer program"))
        said = []
        self.assertIn("is now master-1400-1b2c3d4", pictures.renew(said.append))
        self.assertIn("It is tried first", said[0])
        self.assertEqual(pictures.program().read_bytes(), b"a newer program")
        self.assertEqual(len(self.runs), 2)  # the old one and the new one painted the same
        self.assertEqual(sorted(file.name for file in self.home.iterdir()), ["models", "notes.json", "program"])
        self.assertFalse(pictures.is_due())
        self.assertIn("is up to date: master-1400-1b2c3d4", pictures.renew(said.append))

    def test_one_that_is_no_good_goes_away_and_is_not_tried_again(self):
        self.here()
        self.offered("master-1401-1b2c3d4", packed(b"a broken program"))
        real = self.painted

        def paints(command, *given, **more):
            self.color = (0, 0, 0) if "next" in command[0] else (90, 60, 30)
            return real(command, *given, **more)
        with mock.patch.object(turns, "run", paints):
            said = pictures.renew(lambda words: None)
        self.assertIn("was no good here: its picture was empty. The old one stays", said)
        self.assertEqual(pictures.program().read_bytes(), b"a program")
        self.assertEqual(sorted(file.name for file in self.home.iterdir()), ["models", "notes.json", "program"])
        self.assertIn("is up to date: old", pictures.renew(lambda words: self.fail("it was tried again")))

    def test_without_internet_the_old_one_goes_on(self):
        self.here()
        with mock.patch("urllib.request.urlopen", side_effect=OSError("no network")):
            self.assertIn("goes on working", pictures.renew())
        self.assertTrue(pictures.installed())

    def test_it_looks_once_a_week(self):
        self.assertFalse(pictures.is_due())  # nothing is here
        self.here()
        self.assertTrue(pictures.is_due())
        pictures.noted(looked=pictures.time.time() - 6 * 24 * 3600)
        self.assertFalse(pictures.is_due())
        shutil.rmtree(self.home)


if __name__ == "__main__":
    unittest.main()
