#!/usr/bin/env bash
# The same as install_voices.cmd, for Linux: gets natural voices for conversations into tools/voices. It works through Wine, and nobody has tried that on a real Linux desktop yet: tell us how it went.
# install_voices.sh [--yes], --newer, --try "WORDS", or --remove deletes all of it again.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" extras voices "$@"
