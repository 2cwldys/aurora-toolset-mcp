"""Speaks lines with Qwen3-TTS, a model that makes a voice from its description. extra_actors.py runs this in a process of its own: actors.py ASKED.json MODEL

ASKED.json  {"voices": {id: {"how": what it is like, "said": its first line, "seed": 7, "codes": "" or the first line as sound codes}},
             "lines": [{"text", "voice": id, "how": the same with the mood of this line, "file": where the .wav goes}]}
A voice without codes speaks its first line now, and its codes are written beside ASKED.json, as voices.json. A voice with codes goes on from there: its first line stands before each new one, words and
sound, and the model continues in the same voice. So somebody sounds like themselves in another year, on another computer, too. That needs no second model.

What the package asks for and never uses for this is left out (NEVER_USED): it would be 300 MB more. Nothing here goes online."""
import base64
import importlib.abc
import importlib.machinery
import json
import os
import sys
import types
import wave
import zlib
from pathlib import Path

RATE, GROUPS, FRAMES = 24000, 16, 12.5  # samples a second, codes for each moment, moments a second
NEVER_USED = {"sox", "librosa", "soundfile", "onnxruntime", "torchaudio", "scipy", "sklearn", "numba", "soxr", "pandas", "matplotlib"}
SLOWEST, FASTEST = 5.0, 26.0  # letters a second that somebody can say. Anything else is a line that broke off, or one that found no end
TRIES = 4


class Empty(types.ModuleType):
    """Stands in for a package that is only named and never used"""
    __path__ = []

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Empty(name)


class LeftOut(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """librosa and the others are asked for by files that this never calls. transformers looks first whether they are there, and gets told that they aren't"""
    def find_spec(self, name, path=None, target=None):
        asks = sys._getframe(1)
        while asks and "importlib" in asks.f_code.co_filename:
            asks = asks.f_back
        return importlib.machinery.ModuleSpec(name, self, is_package=True) if name.split(".")[0] in NEVER_USED and asks and "qwen_tts" in asks.f_code.co_filename else None

    def create_module(self, spec):
        return Empty(spec.name)

    def exec_module(self, module):
        """There is nothing in it"""


def packed(codes):
    """Sound codes as a short text"""
    return base64.b64encode(zlib.compress(codes.astype("<i2").tobytes(), 9)).decode()


def unpacked(text, numpy):
    return numpy.frombuffer(zlib.decompress(base64.b64decode(text)), "<i2").reshape(-1, GROUPS).astype("i8")


def sounds_right(text, seconds, loudest):
    """Whether that can be this line: neither broken off, nor without an end, nor silent"""
    letters = sum(letter.isalnum() for letter in text)
    return loudest > 0.02 and letters / FASTEST <= seconds <= max(2.5, letters / SLOWEST + 1.5)


class Stage:
    """The model on the graphics card"""
    def __init__(self, folder):
        sys.meta_path.insert(0, LeftOut())
        import numpy
        import torch
        torch.set_num_threads(2)
        from qwen_tts import Qwen3TTSModel
        self.numpy, self.torch = numpy, torch
        self.it = Qwen3TTSModel.from_pretrained(str(folder), device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa")
        self.it.model.generate_speaker_prompt = lambda given: [None] * len(given["ref_code"])  # this model takes no sample of somebody real: only what it said itself goes on
        self.at_once = max(1, min(8, int(torch.cuda.mem_get_info()[0] / 0.35e9)))

    def says(self, some, seed):
        """[(text, how, (first line, its codes) or None)], either all with a first line or none -> [(codes, sound)]"""
        it, torch = self.it, self.torch
        ids = lambda text: it._tokenize_texts([text])[0]
        more, firsts = {}, [torch.from_numpy(first[1]).to("cuda:0") if first else None for _, _, first in some]
        if firsts[0] is not None:
            more = {"ref_ids": [ids(it._build_ref_text(first[0])) for _, _, first in some],
                    "voice_clone_prompt": {"ref_code": firsts, "icl_mode": [True] * len(some), "x_vector_only_mode": [False] * len(some), "ref_spk_embedding": [None] * len(some)}}
        torch.manual_seed(seed)
        longest = max(len(text) for text, _, _ in some)
        with torch.no_grad():
            made, _ = it.model.generate(input_ids=[ids(it._build_assistant_text(text)) for text, _, _ in some], instruct_ids=[ids(it._build_instruct_text(how)) for _, how, _ in some],
                                        languages=["English"] * len(some), non_streaming_mode=True, **it._merge_generate_kwargs(max_new_tokens=int((longest / SLOWEST + 3) * FRAMES)), **more)
            out = []
            for codes, first in zip(made, firsts):
                whole = codes if first is None else torch.cat([first.to(codes.device), codes])
                sound = self.numpy.asarray(it.model.speech_tokenizer.decode([{"audio_codes": whole}])[0][0], "f4")
                out.append((codes.cpu().numpy(), sound[0 if first is None else len(sound) * len(first) // len(whole):]))
        return out

    def all(self, wanted, seeds):
        """Each of them, and once more with another seed if something came out that can't be it -> [(codes, sound)]"""
        out, left = [None] * len(wanted), sorted(range(len(wanted)), key=lambda n: len(wanted[n][0]))
        for again in range(TRIES):
            open_, left = left, []
            for begin in range(0, len(open_), self.at_once):
                some = open_[begin:begin + self.at_once]
                for n, (codes, sound) in zip(some, self.says([wanted[n] for n in some], seeds[some[0]] + 1000 * again), strict=True):
                    out[n] = codes, sound
                    if not sounds_right(wanted[n][0], len(sound) / RATE, float(abs(sound).max(initial=0))):
                        left.append(n)
            if not left:
                break
        if left:
            sys.exit(f"after {TRIES} tries nothing good came of: {wanted[left[0]][0][:80]!r}")
        return out


def main(asked, model):
    asked, folder = json.loads(Path(asked).read_text("utf-8")), Path(asked).parent
    stage, voices = Stage(model), asked["voices"]
    if new := [one for one in voices.values() if not one["codes"]]:
        for one in new:  # each for itself: beside others the same seed would make another voice
            (codes, _), = stage.all([(one["said"], one["how"], None)], [one["seed"]])
            one["codes"] = packed(codes)
        (folder / "voices.json").write_text(json.dumps(voices), "utf-8")
    first = {name: (one["said"], unpacked(one["codes"], stage.numpy)) for name, one in voices.items()}
    lines = asked["lines"]
    for line, (_, sound) in zip(lines, stage.all([(line["text"], line["how"], first[line["voice"]]) for line in lines], [voices[line["voice"]]["seed"] for line in lines])):
        sound = sound / max(1e-6, float(abs(sound).max())) * 0.9
        with wave.open(line["file"], "wb") as file:
            file.setnchannels(1)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes((sound * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    os.environ |= {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1", "TOKENIZERS_PARALLELISM": "false"}
    sys.path.insert(0, os.getcwd())  # its packages: -I leaves out the folder it was started in
    main(*sys.argv[1:])
