#!/usr/bin/env bash
# The same as install_instruments.cmd, for Linux: gets real, recorded instruments for music from words into tools/instruments. It works through Wine, and nobody has tried that on a real Linux desktop yet: tell us how it went.
# install_instruments.sh [--yes], --newer, --try "WORDS", or --remove deletes all of it again.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" extras instruments "$@"
