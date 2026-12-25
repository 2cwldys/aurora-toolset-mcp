#!/usr/bin/env bash
# The same as tell.cmd, for Linux: tell the agent something while it works.
exec "$(dirname "${BASH_SOURCE[0]}")/../linux/aurora.sh" tell "$@"
