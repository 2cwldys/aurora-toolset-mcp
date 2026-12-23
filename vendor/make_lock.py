"""Rewrites requirements.lock from the wheels in vendor/wheels, so setup installs exactly those files."""
import hashlib
from pathlib import Path

here = Path(__file__).resolve().parent
lines = []
for wheel in sorted((here / "wheels").glob("*.whl")):
    name, version = wheel.name.split("-")[:2]
    if name != "pip":
        lines.append(f"{name.replace('_', '-')}=={version} --hash=sha256:{hashlib.sha256(wheel.read_bytes()).hexdigest()}")
(here / "requirements.lock").write_text("\n".join(lines) + "\n", "utf-8", newline="\n")
print(len(lines), "packages locked")
