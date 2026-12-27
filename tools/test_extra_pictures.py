"""Tests of the painter: with a pretend program that paints and a pretend language model. Nothing is downloaded, no window opens, and the graphics card has nothing to do"""
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras  # first: it knows where the others lie
import engine
import extra_pictures
import turns
from PIL import Image

NAME = "sd-cli.exe" if sys.platform == "win32" else "sd-cli"


class Painter(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="pictures_", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.painter = extra_pictures.Painter()
        self.home = self.painter.home = Path(folder.name).resolve() / "pictures"
        self.runs, self.color = [], (90, 60, 30)
        for what in (mock.patch.object(turns, "game", lambda: ""), mock.patch.object(engine, "address", lambda: ""), mock.patch.object(turns, "run", self.painted), mock.patch.object(engine, "cards", lambda: [("a card", 16.0)])):
            what.start()
            self.addCleanup(what.stop)

    def is_here(self, size="large"):
        """The painter is installed, with models of one byte each"""
        for part in (self.painter.pinned["sizes"][size], self.painter.pinned["reader"], self.painter.pinned["finisher"]):
            part["size"] = 1
        for folder, files in (("program", [NAME]), ("models", [one.name for one in self.painter.model(size).values()])):
            (self.home / folder).mkdir(parents=True, exist_ok=True)
            for name in files:
                (self.home / folder / name).write_bytes(b"x")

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

    def test_the_size_goes_by_the_graphics_card(self):
        self.assertEqual([self.painter.advised(gb) for gb in (16, 12, 9.6, 8, 4, 3, 0)], ["large", "large", "large", "small", "small", "", ""])
        self.assertIn("7.2 GB in all from github.com and huggingface.co", self.painter.told())
        self.assertIn("It suits your a card with 16 GB", self.painter.told())
        self.assertIn("5.3 GB in all", self.painter.told("small"))
        with mock.patch.object(engine, "cards", lambda: []):
            self.assertIn("at least 4 GB of memory of its own", self.painter.unfit())
            self.assertFalse(self.painter.installed())

    def test_it_paints_in_the_line_for_the_graphics_card(self):
        self.is_here()
        out = self.painter.paint("a tavern sign with a raven", self.home / "out", many=3, like=["one.png", "two.png"], shape="wide", seed=5)
        self.assertEqual([file.name for file in out], ["picture_0.png", "picture_1.png", "picture_2.png"])
        [(command, kind)] = self.runs
        self.assertEqual(kind, turns.CARD)
        line = " ".join(command)
        for part in ("-p a tavern sign with a raven", "--steps 4", "-W 1216 -H 832", "--batch-count 3", "--seed 5", "--ref-image one.png --ref-image two.png", "--offload-to-cpu"):
            self.assertIn(part, line)
        self.assertNotIn("--circular", line)
        old = out[0].read_bytes()
        self.color = (10, 90, 200)
        self.assertEqual([file.name for file in self.painter.paint("a floor", self.home / "out", many=2, repeats=True)], ["picture_3.png", "picture_4.png"])  # only what is new comes back, and nothing is painted over
        self.assertEqual(out[0].read_bytes(), old)
        self.assertIn("--circular", self.runs[-1][0])  # a floor goes on beside itself, and a thing needn't

    def test_nothing_is_painted_beside_a_game_or_without_the_painter(self):
        with self.assertRaisesRegex(extras.NotThere, r"isn't here yet.*GB in all"):
            self.painter.paint("a box", self.home / "out")
        self.is_here()
        with mock.patch.object(turns, "game", lambda: "Neverwinter Nights"), self.assertRaisesRegex(engine.Problem, "Neverwinter Nights is running"):
            self.painter.paint("a box", self.home / "out")
        self.assertEqual(self.runs, [])

    def test_an_empty_picture_is_none(self):
        self.is_here()
        self.color = (0, 0, 0)
        self.assertEqual(self.painter.paint("a box", self.home / "out"), [])
        self.assertEqual([*(self.home / "out").iterdir()], [])
        with self.assertRaisesRegex(engine.Problem, "its picture was empty"):  # and a newer program that paints only those is no good
            self.painter.works("program")

    def test_a_painter_that_fails_says_why(self):
        self.is_here()
        with mock.patch.object(turns, "run", lambda *_, **__: mock.Mock(returncode=1, stdout="loading\n", stderr="[ERROR] out of memory\n")), self.assertRaisesRegex(engine.Problem, "out of memory"):
            self.painter.paint("a box", self.home / "out")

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
            self.assertEqual(extra_pictures.language_model_rests(), ["qwen3.5:9b"])
        self.assertEqual(asked, [{"model": "qwen3.5:9b", "keep_alive": 0}])
        with mock.patch.object(engine, "address", lambda: "http://127.0.0.1:9"):
            self.assertEqual(extra_pictures.language_model_rests(), [])  # it has just gone: then the card is free


if __name__ == "__main__":
    unittest.main()
