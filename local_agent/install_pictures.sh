#!/usr/bin/env bash
# The same as install_pictures.cmd, for Linux: gets the painter for image help into local_agent/pictures. It paints through Wine, and nobody has tried that on a real Linux desktop yet: tell us how it went.
# install_pictures.sh [--yes], --newer, --try "WORDS", or --remove deletes all of it again.
aurora="$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh"
case "${1:-}" in
	--newer | --try | --remove) exec "$aurora" pictures "$@" ;;
esac
exec "$aurora" pictures --install "$@"
