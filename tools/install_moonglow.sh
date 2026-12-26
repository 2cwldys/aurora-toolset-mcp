#!/usr/bin/env bash
# The same as install_moonglow.cmd, for Linux: gets the Moonglow toolset into tools/moonglow. It works through Wine, and nobody has tried that on a real Linux desktop yet: tell us how it went.
# install_moonglow.sh [--yes], --newer, --try MODULE.mod, or --remove deletes all of it again.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" extras moonglow "$@"
