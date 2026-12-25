#!/usr/bin/env bash
# setup.sh -- checks and sets up the tile maker on Linux, as setup.cmd does on Windows. Safe to run again. It installs only npm packages, into this folder.
#
#   nwntilemaker/setup.sh            look for everything, install the npm packages, run the tests
#   nwntilemaker/setup.sh --build    also build and check every tileset, which takes a few minutes
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
failed=0
pass() { echo "  [ok]   $*"; }
warn() { echo "  [warn] $*"; }
fail() { echo "  [FAIL] $*"; failed=$((failed + 1)); }

echo "NWN tile maker, by Gryphoth"
if ! command -v node >/dev/null; then
	fail "Node.js not found. Install version 22 or later: nodejs.org, or your package manager."
elif [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 22 ]; then
	pass "Node $(node --version)"
else
	fail "Node $(node --version) is too old. Version 22 or later is needed."
fi
if command -v npm >/dev/null; then
	if npm ci --no-audit --no-fund --loglevel=error; then pass "Packages installed"; else fail "npm ci failed. See the messages above."; fi
else
	fail "npm not found. It comes with Node.js; some systems have it as a package of its own."
fi
if [ -f .env ]; then pass ".env already exists, left as it is"; else cp .env.example .env && pass "Created .env from .env.example"; fi
grep -Eq '^[[:space:]]*ANTHROPIC_API_KEY[[:space:]]*=[[:space:]]*[^[:space:]]' .env || warn "No API key in .env. Only the ai, auto and review commands need one."
if [ "$failed" -eq 0 ]; then
	blender="$(node --env-file-if-exists=.env -e 'import("./tools/lib/project.js").then((p) => console.log(p.blenderPath())).catch(() => {})')"
	if [ -z "$blender" ]; then
		fail "Blender not found. Install version 4.2 or later: blender.org, or your package manager. Or set BLENDER_PATH in .env."
	else
		version="$("$blender" --version 2>/dev/null | sed -n 's/^Blender \([0-9]*\.[0-9]*\).*/\1/p' | head -n 1)"
		if [ -z "$version" ]; then
			warn "Found $blender but could not read its version."
		elif [ "$(printf '4.2\n%s\n' "$version" | sort -V | head -n 1)" = 4.2 ]; then
			pass "Blender $version at $blender"
		else
			fail "Blender $version at $blender is too old. Version 4.2 or later is needed."
		fi
	fi
fi
if [ "$failed" -eq 0 ] && [ "${1:-}" = --build ]; then
	node tools/tileforge.js build --all --jobs 2 || fail "Build failed."
	node tools/tileforge.js verify --all || fail "Verify failed."
	if node tools/regress.js; then pass "zsd01 still matches the hak proven in Aurora"; else fail "Regression check failed."; fi
fi
if [ "$failed" -eq 0 ]; then
	if node --test --test-reporter=dot tools/test/*.test.js; then pass "All tests pass"; else fail "Tests failed."; fi
fi
if [ "$failed" -gt 0 ]; then echo "  $failed problem(s) to fix. Fix the [FAIL] lines and run this again."; else echo "  Ready. Ask your agent for a tileset."; fi
exit "$failed"
