#!/usr/bin/env bash
# server.sh -- a Neverwinter Nights: Enhanced Edition server with NWNX. Aurora toolset MCP puts it into the folder of each server.
#
#   bash server.sh start      start it (the first time with Docker it downloads the server and NWNX)
#   bash server.sh stop       stop it
#   bash server.sh restart    after a change of the module or of server.env
#   bash server.sh status     does it run?
#   bash server.sh log        write the newest messages to logs/nwnx.txt and show the last ones
#
# It uses Docker. To run it without Docker, set these two first:
#   NWN_SERVER   the unpacked dedicated server of the game, the folder with bin and data
#   NWNX_FOLDER  the unpacked NWNX-EE.zip of the same build
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
mkdir -p logs home/modules home/hak home/tlk home/override home/servervault home/database

die() { echo "  $*" >&2; exit 1; }

names() {  # a module may write a hak's name with capitals: on Linux that is another name
	local small wanted
	[ -f home/names.txt ] || return 0
	while read -r small wanted; do
		if [ -n "$wanted" ] && [ ! -e "home/$wanted" ]; then ln -s "$(basename "$small")" "home/$wanted"; fi
	done < home/names.txt
}

# ---- with Docker
compose() {
	command -v docker >/dev/null || die "Docker is needed: https://docs.docker.com/engine/install/. Or set NWN_SERVER and NWNX_FOLDER, see the top of this file."
	docker compose version >/dev/null 2>&1 || die "Docker is here, but not its part 'compose': https://docs.docker.com/compose/install/linux/"
	docker compose "$@"
}

# ---- without Docker
running() { [ -f logs/server.pid ] && kill -0 "$(cat logs/server.pid)" 2>/dev/null; }

keep_running() {  # start it again after a crash, but not forever
	local began result tries=0
	local -a args=(-port "${NWN_PORT:-5121}" -interactive -servername "${NWN_SERVERNAME:-NWNX}" -publicserver "${NWN_PUBLICSERVER:-0}" -maxclients "${NWN_MAXCLIENTS:-32}"
		-minlevel "${NWN_MINLEVEL:-1}" -maxlevel "${NWN_MAXLEVEL:-40}" -pauseandplay "${NWN_PAUSEANDPLAY:-1}" -pvp "${NWN_PVP:-1}" -servervault "${NWN_SERVERVAULT:-1}" -elc "${NWN_ELC:-1}"
		-ilr "${NWN_ILR:-1}" -gametype "${NWN_GAMETYPE:-0}" -oneparty "${NWN_ONEPARTY:-0}" -difficulty "${NWN_DIFFICULTY:-3}" -autosaveinterval "${NWN_AUTOSAVEINTERVAL:-0}"
		-playerpassword "${NWN_PLAYERPASSWORD:-}" -dmpassword "${NWN_DMPASSWORD:-}" -adminpassword "${NWN_ADMINPASSWORD:-}" -reloadwhenempty "${NWN_RELOADWHENEMPTY:-0}"
		-module "$NWN_MODULE" -userdirectory "$1/home")
	cd "$NWN_SERVER/bin/linux-x86"
	while [ ! -f "$1/logs/stopping" ]; do
		began=$SECONDS
		result=0
		LD_PRELOAD="$NWNX_FOLDER/NWNX_Core.so" NWNX_CORE_LOAD_PATH="$NWNX_FOLDER" ./nwserver-linux "${args[@]}" <>"$1/logs/console" >>"$1/logs/nwnx.txt" 2>&1 || result=$?
		echo "server.sh: the server ended with $result" >>"$1/logs/nwnx.txt"
		if [ "$result" = 0 ]; then break; fi
		if [ $((SECONDS - began)) -gt 600 ]; then tries=0; fi
		tries=$((tries + 1))
		if [ "$tries" -ge 5 ]; then echo "server.sh: it crashed 5 times in a row, so it is not started again" >>"$1/logs/nwnx.txt"; break; fi
		sleep 5
	done
	rm -f "$1/logs/server.pid" "$1/logs/stopping"
}

start_here() {
	[ -x "$NWN_SERVER/bin/linux-x86/nwserver-linux" ] || die "There is no bin/linux-x86/nwserver-linux in $NWN_SERVER."
	[ -f "${NWNX_FOLDER:-}/NWNX_Core.so" ] || die "Set NWNX_FOLDER to the unpacked NWNX-EE.zip: there is no NWNX_Core.so in '${NWNX_FOLDER:-}'."
	if running; then die "It runs already. bash server.sh restart"; fi
	NWN_SERVER="$(cd "$NWN_SERVER" && pwd)"
	NWNX_FOLDER="$(cd "$NWNX_FOLDER" && pwd)"
	set -a
	# shellcheck source=/dev/null
	. ./server.env
	# shellcheck source=/dev/null
	. ./passwords.env
	set +a
	[ -p logs/console ] || { rm -f logs/console; mkfifo logs/console; }
	rm -f logs/stopping
	: >logs/nwnx.txt
	keep_running "$PWD" >/dev/null 2>&1 </dev/null &
	echo $! >logs/server.pid
	disown
	sleep 3
	running || die "It ended at once. See logs/nwnx.txt."
	echo "  It is starting. bash server.sh log shows what it says."
}

stop_here() {
	running || { echo "  It doesn't run."; return 0; }
	touch logs/stopping
	echo exit 1<>logs/console  # read and write, so that it doesn't wait for a reader
	for _ in $(seq 60); do running || break; sleep 1; done
	if running; then
		pkill -TERM -P "$(cat logs/server.pid)" || true
		sleep 3
	fi
	echo "  Stopped."
}

start() {
	[ -f home/modules/"$(sed -n "s/^NWN_MODULE=['\"]\(.*\)['\"]$/\1/p" server.env)".mod ] || die "The module isn't in home/modules."
	[ -f passwords.env ] || printf '' >passwords.env
	names
	if [ -n "${NWN_SERVER:-}" ]; then start_here; else compose up -d && echo "  It is starting. bash server.sh log shows what it says."; fi
}
stop() { if [ -n "${NWN_SERVER:-}" ]; then stop_here; else compose down && echo "  Stopped."; fi; }
status() {
	if [ -n "${NWN_SERVER:-}" ]; then
		if running; then echo "  It runs."; else echo "  It doesn't run."; fi
	else compose ps; fi
}
log() {
	if [ -z "${NWN_SERVER:-}" ]; then compose logs --no-color --no-log-prefix --tail 5000 >logs/nwnx.txt 2>&1 || true; fi
	tail -n 60 logs/nwnx.txt
}

if [ "${1:-}" = --told ]; then  # for the agent: what is said goes into a file
	shift
	result=0
	rm -f logs/told.txt
	bash server.sh "$@" >logs/told.partial 2>&1 || result=$?
	echo "ended $result" >>logs/told.partial
	mv logs/told.partial logs/told.txt
	exit 0
fi
case "${1:-help}" in
	start) start ;;
	stop) stop ;;
	restart) stop; start ;;
	status) status ;;
	log) log ;;
	*) sed -n '2,13p' server.sh | sed 's/^# \{0,1\}//' ;;
esac
