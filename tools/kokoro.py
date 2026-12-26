"""Speaks lines with Kokoro: kokoro.py LINES.json FOLDER_OF_THE_MODEL. extra_voices.py runs it in a process of its own, for only there its packages are known: they lie in the current folder.

LINES.json: [{"text", "voice": {name: how much of it}, "speed", "rate": what a sample a second is called, "file": the .wav to write}]. First the text becomes sounds (espeak-ng), then the sounds a voice."""
import ctypes
import json
import re
import sys
import wave
from pathlib import Path

RATE, MOST = 24000, 480  # samples a second, and sounds that it can say in one go
STOPS = re.compile(r"([;:,.!?…—\"“”()]+\s*|\s+[-–]\s+)")
# How espeak-ng writes a sound, and how Kokoro learned it. ^ ties two that belong together. After the table that its makers use for words which their own dictionary doesn't have (misaki, Apache-2.0)
ALIKE = [("ʔˌn̩", "tᵊn"), ("ʔn̩", "tᵊn"), ("ʔn", "tᵊn"), ("ʔ", "t"), ("a^ɪ", "I"), ("a^ʊ", "W"), ("d^ʒ", "ʤ"), ("e^ɪ", "A"), ("t^ʃ", "ʧ"), ("ɔ^ɪ", "Y"), ("ə^l", "ᵊl"), ("ʲo", "jo"), ("ʲə", "jə"), ("ʲ", ""),
         ("e^ə", "ɛː"), ("ə^ʊ", "Q"), ("i^ə", "ɪə"), ("iə", "ɪə"), ("ɚ", "əɹ"), ("r", "ɹ"), ("x", "k"), ("ç", "k"), ("ɐ", "ə"), ("ɬ", "l"), ("e", "A"), ("o", "ɔ"), ("̃", "")]


def learned(sounds):
    """What espeak-ng wrote, in the signs that Kokoro knows"""
    for old, new in ALIKE:
        sounds = sounds.replace(old, new)
    return re.sub(r"(\S)̩", r"ᵊ\1", sounds).replace("̩", "").replace("^", "")


def stop(signs):
    """How Kokoro shall pause here: each kind of pause has one sign"""
    signs = re.sub(r"\s", "", signs)
    if signs in ("-", "–"):
        return "—"
    return "…" if signs.startswith("..") else signs[0] if len({*signs}) == 1 else signs


def written(text, say):
    """The whole text in sounds, with its pauses. say: some words -> how espeak-ng writes them"""
    out = ""
    for part in STOPS.split(text):
        if STOPS.fullmatch(part):
            out += stop(part) + " "
        elif part.strip():
            out += (" " if out and not out.endswith(" ") else "") + learned(re.sub(r"\s+", " ", say(part.strip())).strip())
    return out.strip()


def pieces(sounds, most=MOST):
    """As many sentences together as it can say in one go. One that is longer alone is taken apart at a comma, or else between two words: nothing of it is lost"""
    out = [""]
    for sentence in re.findall(r"[^.!?…]+[.!?…]*\s*|[.!?…]+\s*", sounds):
        if len(out[-1]) + len(sentence) > most:
            out.append("")
        while len(sentence) > most:
            at = max(sentence.rfind(", ", 0, most) + 2 if ", " in sentence[most // 3:most] else 0, 0) or sentence.rfind(" ", 0, most) + 1 or most
            out[-1:] = [sentence[:at], ""]
            sentence = sentence[at:]
        out[-1] += sentence
    return [one.strip() for one in out if one.strip()]


class Speech:
    """espeak-ng as British English: words in the letters of the phonetic alphabet"""
    def __init__(self, folder):
        self.lib = ctypes.CDLL(str(next(folder.glob("*espeak-ng*.dll"))))
        self.lib.espeak_TextToPhonemes.restype = ctypes.c_char_p
        self.lib.espeak_TextToPhonemes.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_int, ctypes.c_int]
        if self.lib.espeak_Initialize(2, 0, folder.name.encode(), 0) < 0 or self.lib.espeak_SetVoiceByName(b"en"):  # its folder as seen from here: it can't read a long path, or one with an umlaut
            raise SystemExit("espeak-ng doesn't start")

    def __call__(self, words):
        held, said = ctypes.create_string_buffer(words.encode()), []
        at = ctypes.c_void_p(ctypes.addressof(held))
        while at.value:  # a sentence at a time
            said.append((self.lib.espeak_TextToPhonemes(ctypes.byref(at), 1, 0x82 | ord("^") << 8) or b"").decode("utf-8", "replace"))
        return " ".join(said)


def main(lines, model):
    sys.path.insert(0, str(Path.cwd()))
    import numpy as np
    import onnxruntime
    known = json.loads((model / "tokenizer.json").read_text("utf-8"))["model"]["vocab"]
    how = onnxruntime.SessionOptions()
    how.intra_op_num_threads, how.log_severity_level = 4, 3
    speaks = onnxruntime.InferenceSession(str(model / "onnx" / "model.onnx"), how, providers=["CPUExecutionProvider"])
    say, voice = Speech(Path.cwd() / "espeakng_loader"), lambda name: np.fromfile(model / "voices" / f"{name}.bin", "<f4").reshape(-1, 1, 256)
    for line in lines:
        mixed = sum(part * voice(name) for name, part in line["voice"].items()) / sum(line["voice"].values())
        sounds, out = written(line["text"], say), [np.zeros(1, "f4")]
        for piece in pieces(sounds):
            if ids := [known[sign] for sign in piece if sign in known]:
                out.append(speaks.run(None, {"input_ids": np.array([[0, *ids, 0]], "i8"), "style": mixed[len(ids)].astype("f4"), "speed": np.array([line["speed"]], "f4")})[0].reshape(-1))
        whole = np.concatenate(out)
        with wave.open(line["file"], "wb") as file:
            file.setparams((1, 2, line.get("rate", RATE), 0, "NONE", ""))
            file.writeframes((np.clip(whole, -1, 1) * 32767).astype("<i2").tobytes())
        print(json.dumps({"file": line["file"], "sounds": sounds, "seconds": round(len(whole) / RATE, 2)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(json.loads(Path(sys.argv[1]).read_text("utf-8")), Path(sys.argv[2]))
