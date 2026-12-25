#!/usr/bin/env bash
# outside.sh -- runs one program of Linux for Aurora toolset MCP, which itself runs through Wine. Only aurora_mcp/outside.py calls it.
#
#   outside.sh FOLDER    FOLDER/call holds the folder to work in, the most seconds, and the command with its words, each ended by a zero byte.
#                        It writes FOLDER/out and FOLDER/err, and at the end FOLDER/code. A file FOLDER/stop ends the program.
set -uo pipefail
cd "$1" || exit 1
box="$PWD"
mapfile -d '' -t words < call
if [ -n "${AURORA_PATH:-}" ]; then export PATH="$AURORA_PATH"; fi  # Wine has its own
# What Wine needs would disturb programs of Linux, above all a Proton's own libraries
unset LD_LIBRARY_PATH LD_PRELOAD

finish() { echo "$1" > "$box/code.partial" && mv "$box/code.partial" "$box/code"; exit 0; }

cd "${words[0]}" 2> "$box/err" || finish 126
set -m  # a group of its own, so that all it starts can be ended with it
"${words[@]:2}" > "$box/out" 2> "$box/err" < /dev/null &
program=$!
end=$((SECONDS + words[1]))
code=
while kill -0 "$program" 2>/dev/null; do
	if [ -e "$box/stop" ]; then code=143; elif [ "$SECONDS" -ge "$end" ]; then code=124; fi
	if [ -n "$code" ]; then
		kill -TERM -- "-$program" 2>/dev/null
		sleep 0.5
		kill -KILL -- "-$program" 2>/dev/null
		break
	fi
	sleep 0.1
done
wait "$program" 2>/dev/null
ended=$?
finish "${code:-$ended}"
