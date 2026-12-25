#!/usr/bin/env bash
# setup.sh -- the texture upscaler on Linux, as a program of Linux: through Wine it would not reach the graphics card.
#
#   upscaler/setup.sh           looks at the graphics card, then downloads into this folder: about 100 MB, with an NVIDIA card about 1.2 GB
#   upscaler/setup.sh --cpu     only for the processor: small, but slow
#   upscaler/setup.sh --again   everything anew
#
# linux/ is a Python environment with packages from PyPI, model/ holds the model. Delete both folders to remove it all.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
die() { echo "  $*" >&2; exit 1; }

card= again=
for word in "$@"; do
	case "$word" in
		--cpu) card=cpu ;;
		--again) again=--again ;;
		--quiet) ;;
		*) die "Not known: $word" ;;
	esac
done

runtime() {  # card -> the packages that run the model on it. Fixed versions, as in setup.py
	case "$1" in
		nvidia) echo "onnxruntime-gpu[cuda,cudnn]==1.32.0" ;;
		amd) echo "onnxruntime-migraphx==1.27.1" ;;
		*) echo "onnxruntime==1.32.0" ;;
	esac
}

[ "$(uname -m)" = x86_64 ] || die "Only x86-64 computers are supported here."
python="${PYTHON:-python3}"
command -v "$python" >/dev/null || die "python3 is needed. Install it with your package manager."
"$python" -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] <= (3, 14))' || die "Python 3.11 to 3.14 is needed. If you have one beside the usual one: PYTHON=python3.13 upscaler/setup.sh"
if [ -z "$card" ]; then
	card=cpu
	if command -v nvidia-smi >/dev/null && nvidia-smi -L >/dev/null 2>&1; then
		card=nvidia
	elif grep -qs 0x1002 /sys/class/drm/card*/device/vendor; then
		if compgen -G "/opt/rocm/lib/libmigraphx_c.so*" >/dev/null; then card=amd; else echo "  For your AMD card, AMD's ROCm with MIGraphX is needed in /opt/rocm. Without it the processor does the work."; fi
	fi
fi
if [ -n "$again" ] || ! [ -x linux/bin/python ] || [ "$(cat linux/card 2>/dev/null)" != "$card" ]; then
	echo "--- packages for: $card"
	rm -rf linux linux.partial
	"$python" -m venv linux || { rm -rf linux; die "Python can't make an environment. On Debian and Ubuntu install python3-venv."; }
	linux/bin/python -m pip install --quiet --disable-pip-version-check "numpy>=2,<3" "pillow>=11,<14" "$(runtime "$card")" || { rm -rf linux; die "The packages couldn't be installed. Nothing is left behind; run this again."; }
	echo "$card" > linux/card
fi
linux/bin/python setup.py --model $again
