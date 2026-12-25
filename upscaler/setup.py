"""Downloads what the upscaler needs into this folder, about 90 MB: two packages from PyPI and one model from its author's GitHub page. Nothing else is touched.
--model gets only the model: setup.sh, for Linux, gets the packages in its own way."""
import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGES, MODEL = HERE / "packages", HERE / "model" / "4xTextureDAT2_otf.onnx"
PYPI = "https://files.pythonhosted.org/packages/"
WANTED = [  # (what, where, its SHA-256)
    ("numpy 2.5.5", PYPI + "45/74/bb9161943fb65caf24e4bb04c788f5c7815e6cb78ac595e7f46781033c82/numpy-2.5.5-cp313-cp313-win_amd64.whl",
     "e0608d1585557b68dcb6a70a41654f7536567960afad79d91752d2863b242b68"),
    ("onnxruntime-directml 1.24.4", PYPI + "60/53/2bd2696fac19cf8ca55496a0bcfe431f3aff9579eabbb0e231dc238acf6f/onnxruntime_directml-1.24.4-cp313-cp313-win_amd64.whl",
     "2f1031cb2281e5b27cca9efe0b9399317c7286e4d226f7a79d4ab79bbd94d19e")]
MODEL_FROM = "https://github.com/Phhofm/models/releases/download/4xTextureDAT2_otf/4xTextureDAT2_otf_fp32_opset17.onnx"
MODEL_SUM = "1983ca762d159b33e029e36adfca3b90b7d934321f0d64ffb0a2ca692f682559"


def fetched(what, where, checksum):
    print(f"--- {what}", flush=True)
    with urllib.request.urlopen(where, timeout=60) as answer:
        data = answer.read()
    if hashlib.sha256(data).hexdigest() != checksum:
        raise SystemExit(f"{what} is not what was expected, so it was not used: {where}")
    return data


def ready():
    return MODEL.is_file() and (PACKAGES / "onnxruntime").is_dir() and (PACKAGES / "numpy").is_dir()


if __name__ == "__main__":
    if (MODEL.is_file() if "--model" in sys.argv else ready()) and "--again" not in sys.argv:
        print("Everything is there already.")
        raise SystemExit
    for package in () if "--model" in sys.argv else WANTED:
        zipfile.ZipFile(io.BytesIO(fetched(*package))).extractall(PACKAGES)
    data = fetched("the model 4xTextureDAT2_otf by Philip Hofmann (CC BY 4.0)", MODEL_FROM, MODEL_SUM)
    MODEL.parent.mkdir(exist_ok=True)
    MODEL.with_suffix(".partial").write_bytes(data)
    MODEL.with_suffix(".partial").replace(MODEL)
    print("Done. Ask the agent for sharper textures, or see README.md here.")
