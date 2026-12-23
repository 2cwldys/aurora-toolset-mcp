#!/usr/bin/env bash
# aurora.sh -- Aurora toolset MCP on Linux, through Wine. EXPERIMENTAL: see docs/LINUX.md.
#
#   linux/aurora.sh setup            build runtime/ from the files in this folder
#   linux/aurora.sh test             run the tests under Wine
#   linux/aurora.sh connect          add it to Claude Code (connect --remove takes it out)
#   linux/aurora.sh tell [words]     tell Claude something while it works
#   linux/aurora.sh install-agent    get the local agent's model (needs Ollama for Linux)
#   linux/aurora.sh agent [...]      talk to the local agent
#
# The toolset is a Windows program, so it and this server run in the same Wine prefix: set WINEPREFIX if it isn't ~/.wine,
# and WINE for another Wine, such as a Proton build's.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export WINE="${WINE:-wine}" WINEPREFIX="${WINEPREFIX:-$HOME/.wine}" WINEDEBUG="${WINEDEBUG:--all}"
python=runtime/python.exe
zip=vendor/python-3.13.17-embed-amd64.zip
sum=9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38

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
	"$WINE" "$python" 'aurora_mcp\aurora_mcp.py' --check || echo "  Something is missing: see docs/LINUX.md."
	echo "  Done. Next: linux/aurora.sh connect"
}

connect() {
	need claude
	if [ "${1:-}" = --remove ]; then claude mcp remove --scope user aurora; return; fi
	ready
	local settings=(-e "WINEPREFIX=$WINEPREFIX" -e "WINEDEBUG=$WINEDEBUG") name
	for name in NWN_ROOT NWN_HOME AURORA_TOOLSET; do
		if [ -n "${!name:-}" ]; then settings+=(-e "$name=${!name}"); fi
	done
	claude mcp add --scope user aurora "${settings[@]}" -- "$(command -v "$WINE")" "$PWD/$python" "$PWD/aurora_mcp/aurora_mcp.py"
}

install_agent() {
	command -v ollama >/dev/null || die "Install Ollama first: https://ollama.com/download/linux"
	ready
	if [ -n "${1:-}" ]; then set -- --model "$1"; fi
	"$WINE" "$python" 'local_agent\agent.py' --setup "$@"
}

command="${1:-help}"
[ $# -eq 0 ] || shift
case "$command" in
	setup) setup ;;
	connect) connect "$@" ;;
	install-agent) install_agent "$@" ;;
	test) ready; "$WINE" "$python" 'aurora_mcp\test_harness.py' "$@"; "$WINE" "$python" 'local_agent\test_agent.py' ;;
	tell) ready; exec "$WINE" "$python" 'aurora_mcp\inbox.py' "$@" ;;
	agent) ready; exec "$WINE" "$python" 'local_agent\agent.py' "$@" ;;
	*) sed -n '2,14p' linux/aurora.sh | sed 's/^# \{0,1\}//' ;;
esac
