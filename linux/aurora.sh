#!/usr/bin/env bash
# aurora.sh -- Aurora toolset MCP on Linux, through Wine. EXPERIMENTAL: see docs/LINUX.md.
#
#   linux/aurora.sh find             where Steam, Heroic, Lutris or Bottles have the game, and what to set for it
#   linux/aurora.sh setup            build runtime/ from the files in this folder
#   linux/aurora.sh test             run the tests under Wine
#   linux/aurora.sh connect          add it to Claude Code (connect --remove takes it out)
#   linux/aurora.sh tell [words]     tell Claude something while it works
#   linux/aurora.sh install-agent    get Ollama and a model for the local agent into local_agent/ollama/ (install-agent NAME: that model)
#   linux/aurora.sh setup-ollama     get only Ollama
#   linux/aurora.sh remove-agent     delete both again
#   linux/aurora.sh agent [...]      talk to the local agent
#   linux/aurora.sh window [...]     the same in your browser, with the living preview beside it
#   linux/aurora.sh wiki [...]       write the wiki's pages into build/wiki (wiki --check: only look for broken links)
#
# The scripts beside the .cmd files do the same: setup.sh, connect.sh, test.sh, local_agent/agent.sh and so on.
#
# The toolset is a Windows program, so it and this server run in the same Wine prefix: set WINEPREFIX if it isn't ~/.wine,
# and WINE for another Wine, such as a Proton build's.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export WINE="${WINE:-wine}" WINEPREFIX="${WINEPREFIX:-$HOME/.wine}" WINEDEBUG="${WINEDEBUG:--all}"
# Wine has a PATH and a home folder of its own. These tell the server where Node.js, Blender, a browser, ffmpeg and the game are.
export AURORA_PATH="$PATH" AURORA_HOME="$HOME"
python=runtime/python.exe
zip=vendor/python-3.13.17-embed-amd64.zip
sum=9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38
# The same version as in local_agent/engine.py.
ollama_site=https://github.com/ollama/ollama/releases/download/v0.40.25
ollama_sum=48dae470e2cf4a5d42d36dcf8a9364facef4bd277bf2a7a5e7518a9991d4ef99
rocm_sum=7f2078a8515bfb6f01a272469e012e602ac6957e05c4b136e44c755f5ad5b265

die() { echo "  $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null || die "$1 is needed. Install it with your package manager."; }
ready() { need "$WINE"; [ -f "$python" ] || die "Run linux/aurora.sh setup first."; }

setup() {
	need "$WINE"; need unzip; need sha256sum
	echo "$sum  $zip" | sha256sum --check --quiet || die "$zip is missing or damaged."
	rm -rf runtime && mkdir runtime
	unzip -q "$zip" -d runtime
	printf 'python313.zip\n.\nLib\\site-packages\n..\\aurora_mcp\nimport site\n' > runtime/python313._pth
	"$WINE" "$python" 'vendor\wheels\pip-26.3.1-py3-none-any.whl\pip' install --quiet --no-index --no-deps --require-hashes \
		--no-warn-script-location --disable-pip-version-check --find-links 'vendor\wheels' \
		--target 'runtime\Lib\site-packages' -r 'vendor\requirements.lock'
	"$WINE" "$python" 'aurora_mcp\aurora_mcp.py' --check || echo "  Something is missing. linux/aurora.sh find looks for the game; docs/LINUX.md says more."
	echo "  Done. Next: linux/aurora.sh connect"
}

connect() {
	need claude
	if [ "${1:-}" = --remove ]; then claude mcp remove --scope user aurora; return; fi
	ready
	local settings=(-e "WINEPREFIX=$WINEPREFIX" -e "WINEDEBUG=$WINEDEBUG" -e "AURORA_PATH=$AURORA_PATH" -e "AURORA_HOME=$AURORA_HOME") name
	for name in NWN_ROOT NWN_HOME AURORA_TOOLSET; do
		if [ -n "${!name:-}" ]; then settings+=(-e "$name=${!name}"); fi
	done
	claude mcp add --scope user aurora "${settings[@]}" -- "$(command -v "$WINE")" "$PWD/$python" "$PWD/aurora_mcp/aurora_mcp.py"
}

fetch() {  # name, checksum: download, check and unpack one file of Ollama
	echo "  Downloading $1"
	curl --fail --location --retry 5 --continue-at - --output "local_agent/ollama/download/$1" "$ollama_site/$1" || die "The download stopped. Run this again to go on."
	echo "$2  local_agent/ollama/download/$1" | sha256sum --check --quiet || { rm -f "local_agent/ollama/download/$1"; die "$1 was damaged on the way. Run this again."; }
	tar --zstd -xf "local_agent/ollama/download/$1" -C local_agent/ollama/program.partial
}

setup_ollama() {
	[ ! -x local_agent/ollama/program/bin/ollama ] || return 0
	[ "$(uname -m)" = x86_64 ] || die "Only x86-64 computers are supported here."
	need curl; need tar; need zstd; need sha256sum
	rm -rf local_agent/ollama/program.partial && mkdir -p local_agent/ollama/download local_agent/ollama/program.partial
	fetch ollama-linux-amd64.tar.zst "$ollama_sum"
	if grep -qs 0x1002 /sys/class/drm/card*/device/vendor; then fetch ollama-linux-amd64-rocm.tar.zst "$rocm_sum"; fi  # an AMD card
	rm -rf local_agent/ollama/program && mv local_agent/ollama/program.partial local_agent/ollama/program && rm -rf local_agent/ollama/download
	echo "  Ollama is ready in $PWD/local_agent/ollama"
}

gpu_memory() {  # GB of the largest graphics card, or nothing. Under 3 GB it is one built into the processor
	{
		if command -v nvidia-smi >/dev/null; then nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | awk '$1 > 0 {print $1 / 1024}' || true; fi
		cat "${DRM:-/sys/class/drm}"/card*/device/mem_info_vram_total 2>/dev/null | awk '{print $1 / 1024 / 1024 / 1024}' || true  # AMD
	} | sort -g | tail -1 | awk '$1 >= 3 {print $1}'
}

with_ollama() {  # run a command while our Ollama runs; an address in AURORA_OLLAMA goes first
	local port pid result=0 try
	if [ -z "${AURORA_GPU_GB:-}" ]; then
		AURORA_GPU_GB="$(gpu_memory)"
		if [ -n "$AURORA_GPU_GB" ]; then export AURORA_GPU_GB; else unset AURORA_GPU_GB; fi
	fi
	if [ -n "${AURORA_OLLAMA:-}" ]; then "$@"; return; fi
	[ -x local_agent/ollama/program/bin/ollama ] || die "Run linux/aurora.sh install-agent first."
	mkdir -p local_agent/ollama/models local_agent/ollama/home
	port=$((20000 + RANDOM % 20000))
	export AURORA_OLLAMA="http://127.0.0.1:$port"
	HOME="$PWD/local_agent/ollama/home" OLLAMA_MODELS="$PWD/local_agent/ollama/models" OLLAMA_HOST="127.0.0.1:$port" OLLAMA_NO_CLOUD=1 \
		local_agent/ollama/program/bin/ollama serve >local_agent/ollama/ollama.log 2>&1 &
	pid=$!
	# shellcheck disable=SC2064  # the number as it is now
	trap "kill $pid 2>/dev/null || true" EXIT
	for try in $(seq 120); do
		if curl --silent --fail "$AURORA_OLLAMA/api/version" >/dev/null; then break; fi
		if [ "$try" = 120 ] || ! kill -0 "$pid" 2>/dev/null; then die "Ollama didn't start. Its messages are in local_agent/ollama/ollama.log"; fi
		sleep 0.5
	done
	"$@" || result=$?
	return "$result"
}

install_agent() {
	[ -f "$python" ] || setup
	ready
	setup_ollama
	if [ -n "${1:-}" ]; then set -- --model "$1"; fi
	with_ollama "$WINE" "$python" 'local_agent\agent.py' --setup "$@"
}

remove_agent() {
	local answer
	read -r -p "  Delete $PWD/local_agent/ollama with Ollama and its models? (y / n) " answer
	case "$answer" in y | Y | yes) rm -rf local_agent/ollama; echo "  Deleted." ;; esac
}

run_tests() {  # all of them, also after one that failed. With names only those
	local failed=0 test
	"$WINE" "$python" 'aurora_mcp\test_harness.py' "$@" || failed=1
	if [ $# -eq 0 ]; then
		"$WINE" "$python" 'aurora_mcp\test_preview.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_switcher.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_rehearsal.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_progress.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_drafts.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_whole.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_phone.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_phonetags.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_release.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_viewpoint.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_meant.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_ontop.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_roomsense.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_layers.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_shelf.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_kept.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_smallgame.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_toolroom.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_ownscripts.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_pitfalls.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_slips.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_lookup.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_worlds.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_growing.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_dyelayers.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_bending.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_easel.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_footprint.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_newmodule.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_parcel.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_takeover.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_store.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_linux.py' || failed=1
		"$WINE" "$python" 'aurora_mcp\test_turns.py' || failed=1
		"$WINE" "$python" 'workflow_harness\test_workflow_harness.py' || failed=1
		"$WINE" "$python" 'workflow_harness\test_patch_notes.py' || failed=1
		"$WINE" "$python" 'workflow_harness\test_tests_stay.py' || failed=1
		"$WINE" "$python" 'workflow_harness\test_leaks.py' || failed=1
		"$WINE" "$python" 'workflow_harness\test_what_changed.py' || failed=1
		"$WINE" "$python" 'workflow_harness\test_engine_rule.py' || failed=1
		"$WINE" "$python" 'workflow_harness\test_speed.py' || failed=1
		"$WINE" "$python" 'workflow_harness\test_old_stays.py' || failed=1
		[ -n "${GITHUB_ACTIONS:-}" ] || "$WINE" "$python" 'workflow_harness\test_docs.py' || failed=1  # GitHub has a job of its own for the docs
		for test in aurora_mcp/libraries/*/test_*.py; do "$WINE" "$python" "$test" || failed=1; done
		"$WINE" "$python" 'local_agent\test_agent.py' || failed=1
		"$WINE" "$python" 'window\test_window.py' || failed=1
	fi
	return $failed
}

command="${1:-help}"
[ $# -eq 0 ] || shift
case "$command" in
	find)
		need python3
		exec python3 aurora_mcp/find_game.py --linux ;;
	setup) setup ;;
	connect) connect "$@" ;;
	install-agent) install_agent "$@" ;;
	setup-ollama) setup_ollama ;;
	remove-agent) remove_agent ;;
	test) ready; run_tests "$@" ;;
	tell) ready; exec "$WINE" "$python" 'aurora_mcp\inbox.py' "$@" ;;
	wiki)
		ready
		if [ $# -eq 0 ]; then set -- --out 'build\wiki' --clean; fi
		exec "$WINE" "$python" 'docs\make_wiki.py' "$@" ;;
	agent) ready; with_ollama "$WINE" "$python" 'local_agent\agent.py' "$@" ;;
	window) ready; with_ollama "$WINE" "$python" 'window\window.py' "$@" ;;
	*) sed -n '2,19p' linux/aurora.sh | sed 's/^# \{0,1\}//' ;;
esac
